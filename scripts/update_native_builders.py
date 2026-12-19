"""Current grouped native adapters; stage only, reuse every model weight."""
import hashlib
import time
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.request
from update_transaction import sha,write_json
from native_idle_policy import transform


def cuda_options(root):
    cuda=root/'runtimes/engine-tools/lib/python3.12/site-packages/nvidia/cu13'
    return ['-DCUDAToolkit_ROOT='+str(cuda),'-DCMAKE_CUDA_COMPILER='+str(cuda/'bin/nvcc'),
            '-DCMAKE_CUDA_HOST_COMPILER=/usr/bin/g++-13','-DCMAKE_CUDA_ARCHITECTURES=86',
            '-DCUDA_cudart_LIBRARY='+str(cuda/'lib/libcudart.so'),
            '-DCUDA_cublas_LIBRARY='+str(cuda/'lib/libcublas.so'),
            '-DCUDA_cublasLt_LIBRARY='+str(cuda/'lib/libcublasLt.so'),
            '-DCMAKE_BUILD_RPATH_USE_ORIGIN=ON','-DCMAKE_BUILD_RPATH=$ORIGIN;'+str(cuda/'lib')]



def verify_cuda_host_headers(root,directory,log):
    """Reject incomplete SDKs before a system profiler header can mix versions."""
    from update_builders import run
    include=root/'runtimes/engine-tools/lib/python3.12/site-packages/nvidia/cu13/include'
    if not (include/'cuda_profiler_api.h').is_file():
        raise RuntimeError('CUDA13 SDK lacks cuda_profiler_api.h; install matching nvidia-cuda-profiler-api before building Maya')
    probe=directory/'cuda-host-headers.cpp'
    probe.write_text('#include <cuda_profiler_api.h>\n#include <cuda_runtime.h>\nstatic_assert(CUDART_VERSION >= 13000 && CUDART_VERSION < 14000);\n')
    run(['g++-13','-std=c++20','-fsyntax-only','-isystem',include,'-isystem',include/'cccl',probe],log,timeout=60)


def file_action(receipt,target,candidate):
    receipt['files'].append({'target':str(target),'candidate':str(candidate)})



# Refreshed for Maya 1.1.65 (upstream added an include beside the one this patch inserts); same changes as v1153.
# v1173 re-anchors the begin_request hunk after the late_check line added upstream in 1.1.73 (#1026).
MAYA_CACHE_PATCH='maya-ds4-file-cache-target-v1173.patch'
# v1165 drops the glm_layer_graph_test hunk (fixed upstream in 1.1.65) and re-anchors the ple_parity hunk.
# v1178 re-anchors the ple_parity hunk on the MAYA_PLE_* names (upstream renamed STRATA_* build options in 1.1.75).
MAYA_QUALIFICATION_PATCH='maya-qualification-v1178.patch'


def stage_maya_pin(root,profile,revision,candidate,directory,receipt):
    from update_builders import canonical
    from maya_cachebound_runtime import verify
    names={'glm-maya':'maya-glm-runtime.json'}
    path=root/'config'/names[profile]
    cfg=json.loads(canonical(root,profile).read_text())
    selected=cfg.get('pinned_runtime',cfg.get('cache_bound_runtime'))
    if selected!={'manifest':'config/'+names[profile]}:raise RuntimeError('Unreviewed Maya manifest selection')
    try:verify(cfg,{'id':profile},root)
    except ValueError as error:raise RuntimeError('Unreviewed Maya runtime identity')from error
    manifest=json.loads(path.read_text());target=root/manifest['binary']['path']
    manifest.update(source_commit=revision,status='Short daily DSH qualification required; see daily ledger',CUDA_toolkit='13.0.88; matching CUDA13 runtime/cuBLAS')
    manifest.pop('release',None);manifest['binary']['sha256']=sha(candidate)
    if 'cache_controller_patch' in manifest:
        manifest['cache_controller_patch']={'path':'patches/'+MAYA_CACHE_PATCH,'sha256':sha(root/'patches'/MAYA_CACHE_PATCH)}
    m=directory/names[profile];write_json(m,manifest);file_action(receipt,target,candidate);file_action(receipt,path,m)


def preserve_maya_vision(old, source, receipt):
    """Retain the separately installed encoder across a frontend directory swap."""
    vision = old / 'build-vision'
    if not vision.exists():
        return
    hashes = {path.relative_to(vision): sha(path)
              for path in vision.rglob('*') if path.is_file()}
    shutil.copytree(vision, source / 'build-vision', symlinks=True)
    for relative, expected in hashes.items():
        original = vision / relative
        candidate = source / 'build-vision' / relative
        if sha(original) != expected or sha(candidate) != expected:
            raise RuntimeError('Maya vision runtime changed during staging')
        receipt.setdefault('protected_files', []).append(
            {'path': str(original), 'sha256': expected})


def maya_build_jobs(component):
    """Parallel compile jobs for the Maya build: MAYA_BUILD_JOBS, the component's build_jobs, else 8 (1 to 32)."""
    value=int(os.environ.get('MAYA_BUILD_JOBS') or component.get('build_jobs') or 8)
    if not 1<=value<=32:raise RuntimeError('Maya build jobs outside 1-32')
    return str(value)


def maya_compile_cache(root,directory,env):
    """CMake launcher options for a ccache kept outside the stage folders; none when ccache is not installed.

    Each run still has a fresh checkout in a fresh stage: CCACHE_BASEDIR makes its absolute paths relative, so
    unchanged files of another stage hit the cache."""
    ccache=shutil.which('ccache')
    if not ccache:return []
    store=root/'runtimes/build-cache/maya';store.mkdir(parents=True,exist_ok=True)
    env.update(CCACHE_DIR=str(store),CCACHE_BASEDIR=str(directory),CCACHE_NOHASHDIR='1',CCACHE_MAXSIZE='20G')
    return ['-DCMAKE_C_COMPILER_LAUNCHER='+ccache,'-DCMAKE_CXX_COMPILER_LAUNCHER='+ccache,'-DCMAKE_CUDA_COMPILER_LAUNCHER='+ccache]


def build_registered_test_executables(build, log, env, jobs='2'):
    """Build excluded targets that CTest registered; never skip missing coverage."""
    from update_builders import run
    listing = json.loads(subprocess.check_output(
        ['ctest', '--test-dir', str(build), '--show-only=json-v1'], text=True))
    missing = set()
    for test in listing['tests']:
        command = test.get('command') or []
        # CTest omits COMMAND for missing executables. Registered names match
        # the CMake targets for these host-only tests.
        if not command:
            name = test['name']
            if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_-]*', name):
                raise RuntimeError('Unexpected missing CTest target name')
            missing.add(name)
    if missing:
        run(['cmake', '--build', build, '--parallel', jobs, '--target', *sorted(missing)], log, env=env)
    return sorted(missing)


def configure_maya_mmq_reference(source):
    """Match ggml's TURING_MMA_AVAILABLE in the CUDA test, leaving HIP untouched."""
    path = source / 'tests/glm_dsa/glmd_mmq_ids_test.cu'
    text = path.read_text()
    marker = "CUDA builds keep the V100 (dp4a) model"
    if marker not in text:
        return False  # upstream has changed the test, do not override its selection
    anchor = '#endif\n    for (int t = 0; t < 64; ++t) {'
    if text.count(anchor) != 1:
        raise RuntimeError('Review changed Maya MMQ reference selection')
    cuda = """#else
    int device = 0;
    cudaDeviceProp props{};
    if (cudaGetDevice(&device) != cudaSuccess ||
        cudaGetDeviceProperties(&props, device) != cudaSuccess) return 1;
    g_mma = props.major * 10 + props.minor >= 75;
    std::printf("CUDA sm_%d%d MMQ reference: %s\\n", props.major, props.minor, g_mma ? "MMA" : "dp4a");
"""
    path.write_text(text.replace('; ' + marker, '').replace(anchor, cuda + anchor))
    return True


def maya_qualification_options(root, directory, source, log, receipt):
    from update_builders import run
    run(['patch', '--batch', '--fuzz=0', '-p1', '-i', root/'patches'/MAYA_QUALIFICATION_PATCH], log, source)
    receipt['mmq_cuda_reference'] = configure_maya_mmq_reference(source)
    python = root/'runtimes/project-maya/.venv/bin/python'
    run([python, '-c', 'import numpy'], log, timeout=60)
    fixture = directory/'ple-fixture'
    run([python, root/'scripts/generate_ple_fixture.py', fixture], log,
        env=dict(os.environ, OPENBLAS_NUM_THREADS='2'), timeout=300)
    # Same PLE table tensor data as the retired IQ1_M shard 3 (only GGUF split-index header bytes differ).
    table = root/'models/strata/models/IQ3_XXS/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_XXS-00002-of-00002.gguf'
    if not table.is_file():
        raise RuntimeError('Existing PLE table required; no automatic weight download')
    receipt['qualification_patch_sha256'] = sha(root/'patches'/MAYA_QUALIFICATION_PATCH)
    receipt['ple_fixture_manifest'] = json.loads((fixture/'fixture.json').read_text())
    return ['-DSTRATA_PYTHON3='+str(python), '-DSTRATA_PLE_FIXTURE_DIR='+str(fixture),
            '-DSTRATA_PLE_PACK='+str(fixture), '-DSTRATA_PLE_GGUF='+str(table)]


def native(root,component,revision,directory,source,log,receipt):
    from update_builders import run
    build=source/'build'
    verify_cuda_host_headers(root,directory,log)
    patch=root/'patches'/MAYA_CACHE_PATCH
    run(['patch','--batch','--fuzz=0','-p1','-i',patch],log,source)
    test=directory/'cache-test'
    run(['g++','-O2','-std=c++20','-pthread','-I'+str(source/'src/ds4'),root/'tools/maya-file-cache-bound/test_cache_bound.cpp','-o',test],log)
    run([test,directory],log)
    options=['-DSTRATA_ENABLE_CUDA=ON','-DSTRATA_BUILD_TESTS=ON','-DSTRATA_BUILD_DSV41=ON']
    options += maya_qualification_options(root,directory,source,log,receipt)
    # Maya 1.2.14 added a launch hook in ds4_kernels.cu. Two CUDA tests
    # omit the library that defines it. The serving target already links it.
    if revision == '7feea0abca26d8ddb92fb6ee1d4aa3f7622e0807':
        cmake = source / 'CMakeLists.txt'
        text = cmake.read_text()
        for target, deps in [('ds4_gguf_test', 'maya_kernels_cpu '), ('ds4_route_count_test', '')]:
            prefix = f'target_link_libraries({target} PRIVATE {deps}'
            line = prefix + '${_maya_gpu_runtime_target})'
            if text.count(line) != 1:
                raise RuntimeError(f'Unexpected Maya 1.2.14 test linkage for {target}')
            text = text.replace(line, prefix + 'maya_kernels ${_maya_gpu_runtime_target})')
        cmake.write_text(text)
    # Owner, December 11 2026 (build time): no entry runs Maya's own Qwen4 engine (qwen4-35b-strata is on Strata),
    # so it is left out of the build; the jobs follow the component's build_jobs (default 8); and a compile cache
    # outside the stage folders is used when ccache is installed. Staging, install and checks are unchanged.
    jobs=maya_build_jobs(component)
    options += ['-DMAYA_QWEN4MOE=OFF']
    env=dict(os.environ,CC='gcc-13',CXX='g++-13',MAX_JOBS=jobs)
    cache=maya_compile_cache(root,directory,env)
    options += cache
    receipt['build']={'jobs':int(jobs),'qwen4moe':False,'compile_cache':bool(cache)}
    started=time.monotonic()
    run(['cmake','-S',source,'-B',build,'-G','Ninja','-DCMAKE_BUILD_TYPE=Release',*options,*cuda_options(root)],log,env=env)
    run(['cmake','--build',build,'--parallel',jobs],log,env=env)
    receipt['additional_test_targets'] = build_registered_test_executables(build,log,env,jobs)
    receipt['build']['seconds']=round(time.monotonic()-started)
    receipt['ctest']=str(build)
    candidate=build/'maya'
    linkage=subprocess.check_output(['ldd',str(candidate)],text=True)
    if 'not found'in linkage or 'libcudart.so.13'not in linkage or 'libcublas.so.13'not in linkage:raise RuntimeError('Maya CUDA library mismatch')
    stage_maya_pin(root,'glm-maya',revision,candidate,directory,receipt)
    old=root/'runtimes/project-maya'
    # Preserve private launch settings and the installed interpreter, never weights.
    run(['cp','-a','--reflink=auto',old/'.venv',source/'.venv'],log,timeout=1800)
    preserve_maya_vision(old, source, receipt)
    for p in old.glob('*.json'):
        tracked=subprocess.run(['git','-C',str(old),'ls-files','--error-unmatch',p.name],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
        if not tracked:
            expected=sha(p);shutil.copy2(p,source/p.name)
            if sha(source/p.name)!=expected:raise RuntimeError('Private Maya config changed during staging')
            receipt.setdefault('protected_files',[]).append({'path':str(p),'sha256':expected})
    p=source/'serve/server.py'
    transformed=transform(p.read_text(),'maya')
    compile(transformed,str(p),'exec')
    p.write_text(transformed)
    receipt['directories'].append({'target':str(old),'candidate':str(source)})
    binaries = [build/'maya']
    if 'deepseek-v4.1-flash-maya' in component['profiles']:
        target = root / 'config/deepseek-1214-runtime.json'
        manifest = json.loads(target.read_text())
        for relative in ('build/maya-ds4', 'serve/server.py'):
            manifest['engines']['maya']['runtimes/project-maya/' + relative] = sha(source / relative)
        staged = directory / target.name
        write_json(staged, manifest)
        file_action(receipt, target, staged)
        binaries.append(build/'maya-ds4')
    if 'mistral-5-nano-maya' in component['profiles']:
        target = root / 'config/mistral-5-nano-maya-runtime.json'
        manifest = json.loads(target.read_text())
        for relative in ('build/maya-nemochonk', 'serve/server.py'):
            manifest['engine_files_sha256'][relative] = sha(source / relative)
        manifest['engine_commit'] = revision
        staged = directory / target.name
        write_json(staged, manifest)
        file_action(receipt, target, staged)
        binaries.append(build/'maya-nemochonk')
    receipt['artifacts'] = [{'path':str(p),'sha256':sha(p)} for p in binaries]


def download(asset,directory):
    name=asset['name']
    if Path(name).name!=name or not asset['browser_download_url'].startswith('https://github.com/Niko1221/Strata/releases/download/'):
        raise RuntimeError('Unexpected Strata asset URL/name')
    size=asset['size']
    if not 0<size<2*1024**3:raise RuntimeError('Strata package outside bounded size')
    path=directory/name
    with urllib.request.urlopen(asset['browser_download_url'],timeout=120)as response,path.open('xb')as out:
        remaining=size
        while remaining:
            data=response.read(min(1024**2,remaining))
            if not data:break
            out.write(data);remaining-=len(data)
        if remaining or response.read(1):raise RuntimeError('Strata asset size mismatch')
    if asset.get('digest')!='sha256:'+sha(path):raise RuntimeError('Strata release digest mismatch')
    return path


FLASH_RUNTIME = 'config/flash-next-strata-runtime.json'


def flash_package(feed):
    package, = [p for p in feed['engine']['packages']
                if p['platform'] == 'linux-x86_64' and p['backend'] == 'cuda' and p['variant'] == 'cuda13']
    if 'sm_86' not in package['archs'] or package['format'] != 'tar.gz':
        raise RuntimeError('Unsupported Flash-Next package')
    return package


def prepare_flash(root, feed, assets, downloads, selected):
    current = json.loads((root / FLASH_RUNTIME).read_text())
    if feed['sequence'] <= current.get('feed_sequence', 131):
        raise RuntimeError('Stale Flash-Next feed')
    package = flash_package(feed)
    installed = root / current['engine_directory']
    if sha(installed / 'engine-component.json') == package['manifest_sha256']:
        selected['reuse_flash'] = str(installed)
    else:
        selected['flash'] = str(download(strata_release_asset(assets, package), downloads))


def verify_flash(feed, paths, dest, ec, updater):
    package = flash_package(feed)
    if 'flash' in paths:
        archive = Path(paths['flash'])
        if sha(archive) != package['sha256']:
            raise RuntimeError('Flash-Next archive digest mismatch')
        folder = dest / 'flash'
        updater.extract(archive, folder, 'tar.gz', 6*1024**3)
    else:
        folder = Path(paths['reuse_flash'])
    if sha(folder / ec.MANIFEST) != package['manifest_sha256']:
        raise RuntimeError('Flash-Next manifest digest mismatch')
    manifest = ec.read_manifest(folder)
    ec.verify_signature(manifest, {**os.environ, ec.ENV_REQUIRE_SIGNED: '1'})
    ec.verify(manifest, full=True)


def stage_flash(root, directory, receipt, feed, cfg):
    target = root / FLASH_RUNTIME
    current = json.loads(target.read_text())
    if sha(root / current['expert_profile']) != current['expert_profile_sha256']:
        raise RuntimeError('Flash-Next expert profile mismatch')
    package = flash_package(feed)
    incoming = directory / 'packages/flash'
    relative = 'runtimes/strata-qwen/current'
    installed = root / relative
    if incoming.exists():
        receipt['directories'].append(dict(target=str(installed), candidate=str(incoming)))
    else:
        relative = current['engine_directory']
        installed = incoming = root / relative
    if sha(incoming / 'engine-component.json') != package['manifest_sha256']:
        raise RuntimeError('Unverified Flash-Next package')
    current.pop('pinned', None)
    current.pop('evidence', None)
    current.pop('engine_manifest', None)
    current.update(engine_version=package['version'], engine_build_id=package['build_id'],
                   engine_directory=relative, engine_binary_sha256=sha(incoming / 'strata'),
                   engine_files=sum(p.is_file() for p in incoming.rglob('*')),
                   manifest_sha256=package['manifest_sha256'], feed_sequence=feed['sequence'],
                   source=package['url'])
    staged = directory / target.name
    write_json(staged, current)
    file_action(receipt, target, staged)
    cfg.update(exe=str(installed / 'strata'), lib_dirs=[str(installed), str(installed / 'lib')])


def strata_shape_package(feed, shape, engine_directory=None):
    packages = feed['shape_engines']['packages']
    matches = [p for p in packages if
               (p['shape'], p['platform'], p['backend'], p['variant']) ==
               (shape, 'linux-x86_64', 'cuda', 'cuda13')]
    if shape == 'q4_lite' and len(matches) > 1:
        # The feed can retain a fallback for older controls alongside the current engine.
        control = feed.get('control', {}).get('version', '')
        def version(value):
            if not isinstance(value, str) or not re.fullmatch(r'[0-9]+(?:[.][0-9]+){2,3}', value):
                raise RuntimeError('Invalid Strata runtime version')
            return tuple(map(int, value.split('.')))
        current = version(control)
        matches = [p for p in matches if p.get('version') == control and
                   (p.get('min_runtime') is None or version(p['min_runtime']) <= current)]
    if len(matches) != 1:
        raise RuntimeError(f'Ambiguous/missing Strata feed entry for shape {shape}')
    package = matches[0]
    if engine_directory is None:
        return package
    manifest = engine_directory / 'engine-component.json'
    if manifest.is_file() and sha(manifest) == package['manifest_sha256']:
        return None
    return package


def strata_release_asset(assets, package):
    """A signed feed can reuse a CUDA archive published under an earlier tag."""
    url = package['url']
    name = Path(url).name
    matches = [a for a in assets if a['name'] == name]
    if not matches:
        match = re.fullmatch(r'https://github[.]com/Niko1221/Strata/releases/download/(v[0-9][a-zA-Z0-9._-]*)/[a-zA-Z0-9._-]+', url)
        if not match:
            raise RuntimeError('Unexpected Strata package location')
        api = 'https://api.github.com/repos/Niko1221/Strata/releases/tags/' + match[1]
        with urllib.request.urlopen(api, timeout=30) as response:
            matches = [a for a in json.load(response)['assets'] if a['browser_download_url'] == url]
    if len(matches) != 1 or matches[0]['digest'] != 'sha256:' + package['sha256']:
        raise RuntimeError('Strata package differs from the signed feed')
    return matches[0]


def stage_qwen4(root, directory, candidate, receipt, feed, release, revision):
    from qwen4_strata_runtime import ENGINE_FILES, LIBRARY_FILES, MANIFEST, MANAGED_DIR
    path = root / MANIFEST
    pins = json.loads(path.read_text())
    pkg = strata_shape_package(feed, 'q4_lite')
    version = feed['control']['version']
    if (candidate/'current/COMMIT').read_text().strip() != revision or (candidate/'current/VERSION').read_text().strip() != version:
        raise RuntimeError('Qwen4 signed control identity mismatch')
    engine = candidate / 'qwen4'
    lib = engine / 'packages/q4lite'
    lib.parent.mkdir(parents=True, exist_ok=True)
    link = engine / 'terminal'
    if not link.is_symlink():
        link.symlink_to('../current')
    if os.readlink(link) != '../current':
        raise RuntimeError('Unexpected Qwen4 control selector')
    incoming = directory / 'packages/q4_lite'
    if incoming.exists():
        if lib.exists():
            lib.rename(directory / 'previous-q4-lite')
        incoming.rename(lib)
    if sha(lib/'engine-component.json') != pkg['manifest_sha256']:
        raise RuntimeError('Qwen4 installed package manifest mismatch')
    pins.update(engine_directory=MANAGED_DIR, library_directory=MANAGED_DIR+'/packages/q4lite',
                engine_version=pkg['version'], engine_commit=revision, control_version=version,
                release=release, feed_sequence=feed['sequence'],
                engine_source=f"Signed Strata {release} feed {feed['sequence']}, Linux x86_64 CUDA 13",
                engine_build=pkg['build_id'], control_note='Shared signed control with managed idle adapter.',
                engine_files_sha256={name:sha(engine/name) for name in sorted(ENGINE_FILES)},
                library_files_sha256={name:sha(lib/name) for name in sorted(LIBRARY_FILES)})
    staged = directory / path.name
    write_json(staged, pins)
    file_action(receipt, path, staged)


def pin_shape_files(manifest, folder, shape, package):
    """Pin the verified package using the same runtime file set as startup."""
    from hy4_flash_strata_runtime import ENGINE_FILES as hy4_files
    from inkling_strata_runtime import ENGINE_FILES as inkling_files
    required = {'hy4': hy4_files, 'inkling2': inkling_files}[shape]
    build = json.loads((folder / 'BUILD.json').read_text())
    if build['shape'] != shape or build['version'] != package['version']:
        raise RuntimeError('Strata shape build identity mismatch')
    manifest['engine_package'] = Path(package['url']).name
    manifest['engine_build_id'] = build['commit'] + '+cuda' + build['cuda']
    if 'engine_commit' in manifest:
        manifest['engine_commit'] = build['commit']
    manifest['engine_files_sha256'] = {name: sha(folder / name) for name in sorted(required)}


def signed_strata(root,component,revision,directory,source,log,receipt):
    """Feed-driven signed Strata staging: updates control and only changed shape engines.

    Flash-Next follows the signed Qwen package.
    """
    from update_builders import run,latest_release,canonical,upstream
    if upstream(component)!=revision:raise RuntimeError('Strata release changed during staging')
    release=latest_release(component);assets=release['assets']
    dl=directory/'downloads';dl.mkdir(parents=True,exist_ok=True)
    selected={}
    for name in ('strata-feed.json','strata-feed.json.sig'):
        selected[name]=str(download(next(a for a in assets if a['name']==name),dl))
    feed_bytes = (dl/'strata-feed.json').read_bytes()
    verify_feed = '''import sys,json,os,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/'terminal'))
os.environ.pop('STRATA_UPDATE_TRUSTED_KEYS',None)
from strata_control import signing
payload = Path(sys.argv[2]).read_bytes()
if hashlib.sha256(payload).hexdigest() != sys.argv[4]:
    raise RuntimeError('Feed changed during verification')
signing.verify_bytes(signing.load_trusted_keys(), payload, json.loads(Path(sys.argv[3]).read_text()))
'''
    run([sys.executable, '-I', '-c', verify_feed, source, dl/'strata-feed.json',
         dl/'strata-feed.json.sig', hashlib.sha256(feed_bytes).hexdigest()], log)
    feed_raw=json.loads(feed_bytes)
    control_version=feed_raw['control']['version']
    ctl_name=f'strata-control-{control_version}-linux-x86_64.tar.gz'
    selected['control']=str(download(next(a for a in assets if a['name']==ctl_name),dl))
    if 'flash-next-strata' in component['profiles']:
        prepare_flash(root, feed_raw, assets, dl, selected)
    q4 = 'qwen4-35b-strata' in component['profiles']
    if q4:
        from qwen4_strata_runtime import MANIFEST
        old = json.loads((root/MANIFEST).read_text())
        pkg = strata_shape_package(feed_raw, 'q4_lite')
        if 'sm_86' not in pkg['archs'] or feed_raw['sequence'] <= old.get('feed_sequence', 154):
            raise RuntimeError('Unsupported Qwen4 GPU or stale Strata feed')
        installed = root/old['library_directory']
        if strata_shape_package(feed_raw, 'q4_lite', installed):
            selected['q4_lite'] = str(download(strata_release_asset(assets, pkg), dl))
        else:
            selected['reuse_q4'] = str(installed)
    shape_specs=[
        ('inkling2','inkling-strata','config/inkling-strata-runtime.json','runtimes/strata-inkling'),
        ('hy4','hy4-flash-strata','config/hy4-flash-strata-runtime.json','runtimes/strata-hy4'),
    ]
    shape_downloads={}
    for shape,profile_id,manifest_rel,target_base in shape_specs:
        if profile_id not in component['profiles']:
            continue
        mpath=root/manifest_rel
        cur=json.loads(mpath.read_text())
        pkg=strata_shape_package(feed_raw,shape,root/cur['engine_directory'])
        if pkg is not None:
            selected[shape]=str(download(strata_release_asset(assets, pkg),dl))
            shape_downloads[shape]=(profile_id,manifest_rel,target_base,pkg)
    verify_code='''import sys,json,os,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(sys.argv[1])/'terminal'))
from strata_control import updater,engine_component as ec,signing,shape_engine
paths=json.loads(sys.argv[2]);dest=Path(sys.argv[3]);os.environ.pop('STRATA_UPDATE_TRUSTED_KEYS',None)
keys=signing.load_trusted_keys()
signing.verify_bytes(keys,Path(paths['strata-feed.json']).read_bytes(),json.loads(Path(paths['strata-feed.json.sig']).read_text()))
signing.install_component_verifier(keys)
feed=json.loads(Path(paths['strata-feed.json']).read_text())
def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()
ctl_pkg=Path(paths['control'])
ctl_entries=[p for p in feed['control']['packages'] if Path(p['url']).name==ctl_pkg.name]
if len(ctl_entries)!=1 or ctl_entries[0]['sha256']!=digest(ctl_pkg):
    raise RuntimeError('Signed feed control digest mismatch')
updater.extract(ctl_pkg,dest/'control','tar.gz',6*1024**3,allow_links=True)
if 'flash' in paths or 'reuse_flash' in paths:
    sys.path.insert(0,sys.argv[4])
    from update_native_builders import verify_flash
    verify_flash(feed,paths,dest,ec,updater)
if 'reuse_q4' in paths:
    folder=Path(paths['reuse_q4'])
    manifest=ec.read_manifest(folder,shape_engine.component_id('q4_lite'))
    ec.verify_signature(manifest,{**os.environ,ec.ENV_REQUIRE_SIGNED:'1'})
    ec.verify(manifest,full=True)
for shape in ('inkling2','hy4','q4_lite'):
    if shape not in paths: continue
    pkg=Path(paths[shape])
    entries=[p for p in feed['shape_engines']['packages'] if p['shape']==shape and Path(p['url']).name==pkg.name]
    if len(entries)!=1 or entries[0]['sha256']!=digest(pkg):
        raise RuntimeError('Signed feed shape engine digest mismatch: '+shape)
    folder=dest/shape
    updater.extract(pkg,folder,'tar.gz',6*1024**3)
    if digest((folder/ec.MANIFEST))!=entries[0]['manifest_sha256']:
        raise RuntimeError('Signed feed manifest digest mismatch: '+shape)
    manifest=ec.read_manifest(folder,shape_engine.component_id(shape));ec.verify_signature(manifest,{**os.environ,ec.ENV_REQUIRE_SIGNED:'1'});ec.verify(manifest,full=True)
'''
    packages=directory/'packages';packages.mkdir(parents=True,exist_ok=True)
    run([sys.executable,'-I','-c',verify_code,source,json.dumps(selected),packages,Path(__file__).resolve().parent],log)
    terminal=root/'runtimes/strata-terminal/terminal';candidate=directory/'terminal'
    run(['cp','-a','--reflink=auto',terminal,candidate],log,timeout=1800)
    control=candidate/control_version
    if control.exists():raise RuntimeError('Existing control version must not be replaced silently')
    (packages/'control').rename(control)
    srv=control/'serve/server.py'
    transformed=transform(srv.read_text(),'strata')
    compile(transformed,str(srv),'exec')
    srv.write_text(transformed)
    link=candidate/'current'
    if not link.is_symlink():raise RuntimeError('Strata current selector is not a symlink')
    link.unlink();link.symlink_to(control_version)
    receipt['directories'].append({'target':str(terminal),'candidate':str(candidate)})
    if q4:
        stage_qwen4(root, directory, candidate, receipt, feed_raw, release['tag_name'], revision)
    # Only Flash-Next runs from the control directory. Shape engines run from the repo.
    for profile_id in component['profiles']:
        if profile_id == 'qwen4-35b-strata':
            continue  # Generated from the verified descriptor, no private preset.
        cfg_path=canonical(root,profile_id)
        if not cfg_path.is_file():
            raise RuntimeError('Missing Strata launch preset for '+profile_id)
        cfg=json.loads(cfg_path.read_text())
        if profile_id=='flash-next-strata':
            stage_flash(root, directory, receipt, feed_raw, cfg)
            cfg['cwd']=str(terminal/control_version)
        elif not any(row[0]==profile_id for row in shape_downloads.values()):
            continue
        for shape,(sp_profile,manifest_rel,target_base,pkg) in shape_downloads.items():
            if sp_profile!=profile_id:
                continue
            ver=pkg['version']
            dest_rel=f'{target_base}/{ver}-linux-x86_64-cuda-cuda13'
            eng_dir=packages/shape
            target_dir=root/dest_rel
            receipt['directories'].append({'target':str(target_dir),'candidate':str(eng_dir)})
            mpath=root/manifest_rel;manifest=json.loads(mpath.read_text())
            manifest.update(release=release['tag_name'],engine_version=ver,engine_directory=dest_rel)
            pin_shape_files(manifest, eng_dir, shape, pkg)
            m_cand=directory/Path(manifest_rel).name;write_json(m_cand,manifest)
            file_action(receipt,mpath,m_cand)
            exe_name=Path(cfg['exe']).name
            cfg.update(exe=str(target_dir/exe_name),lib_dirs=[str(target_dir)])
        c=directory/(profile_id+'-launch-private.json');write_json(c,cfg)
        file_action(receipt,cfg_path,c)
    receipt['strata_feed']={'release':release['tag_name'],'control_version':control_version,
                            'updated_shape_engines':sorted(set(shape_downloads) | ({'q4_lite'} if 'q4_lite' in selected else set()))}


def prepare(root,component,revision,directory,source,log,receipt):
    if component['builder']=='strata-signed':signed_strata(root,component,revision,directory,source,log,receipt)
    else:native(root,component,revision,directory,source,log,receipt)
