"""Install only the guarded ComfyUI and Tela desktop shortcuts; preserve existing apps."""
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
def legacy_content(name, model, video=False):
    return '\n'.join([
        '[Desktop Entry]','Type=Application','Name='+name,
        ('Comment=GPU-only video workflow; open http://127.0.0.1:8188 after readiness' if video else 'Comment=GPU-resident image workflow; open http://127.0.0.1:8188 after readiness'),
        'Exec=/usr/bin/python3 "'+str(ROOT/'scripts/visible_terminal.py')+'" foreground --title "'+name+'" -- /usr/bin/python3 "'+str(ROOT/'scripts/comfy_run.py')+'" --model '+model+(' --video-entry' if video else '')+' --serve --foreground-backend',
        'Path='+str(ROOT),'Terminal=true','Icon=applications-graphics','Categories=Graphics;',''])

def content(name,model,video=False):
    text=legacy_content(name,model,video)
    if not video:return text
    text=text.replace('Categories=Graphics;','Categories=Graphics;\nActions=720p;1080p;')
    base=next(line for line in text.splitlines() if line.startswith('Exec='))
    for resolution in ('720p','1080p'):
        text+='\n[Desktop Action '+resolution+']\nName='+resolution+' video\n'+base+' --video-resolution '+resolution+'\n'
    return text

def legacy_tela_content(name='Tela MiniMax H3'):
    """Guarded `tela serve` API on 127.0.0.1:8765 (MiniMax H3 image and FL2VA video), 3080 Ti only."""
    return '\n'.join([
        '[Desktop Entry]','Type=Application','Name='+name,
        'Comment=Tela MiniMax H3 image and video API on http://127.0.0.1:8765 after readiness (RTX 3080 Ti)',
        'Exec=/usr/bin/python3 "'+str(ROOT/'scripts/visible_terminal.py')+'" foreground --title "'+name+'" -- /usr/bin/python3 "'+str(ROOT/'scripts/tela_run.py')+'" --serve --foreground-backend',
        'Path='+str(ROOT),'Terminal=true','Icon=applications-graphics','Categories=Graphics;',''])

def tela_content(name='Tela MiniMax H3'):
    text = legacy_tela_content(name)
    launch = next(line for line in text.splitlines() if line.startswith('Exec='))
    text += 'Actions=Image;Video;\n'
    for mode in ('Image', 'Video'):
        text += f'\n[Desktop Action {mode}]\nName=Start {mode} API\n{launch} --mode {mode.lower()}\n'
    return text

def install(desktop,text,accepted=()):
    if desktop.exists() and desktop.read_text() not in (text,*accepted):
        raise SystemExit('Different existing shortcut preserved: '+desktop.name)
    desktop.write_text(text);desktop.chmod(0o755)
    subprocess.run(['desktop-file-validate',str(desktop)],check=True)
    subprocess.run(['gio','set',str(desktop),'metadata::trusted','true'],check=False)
    print('Installed Desktop-only '+desktop.stem)

def main():
    for name,model,video in [('ComfyUI Qwen Turbo','qwen-image-2.1-turbo',False),('ComfyUI FLUX3 Klein','flux3-klein',False),('ComfyUI MiniMax H3 Image','minimax-h3-image',False),('ComfyUI Wan 2.2 5B','wan22-5b',True),('ComfyUI LTX 2.3 Mesh','ltx23-mesh',True)]:
        install(Path.home()/'Desktop'/(name+'.desktop'),content(name,model,video),(legacy_content(name,model,video),))
    install(Path.home()/'Desktop/Tela MiniMax H3.desktop',tela_content(),(legacy_tela_content(),))

    # Retire only the exact generic shortcut created during this setup.
    old=Path.home()/'Desktop/ComfyUI Dual GPU.desktop'
    if old.exists():
        previous=content('ComfyUI Dual GPU','qwen-image-2.1-turbo').replace('Comment=GPU-resident image workflow;', 'Comment=Guarded GPU-resident image workflows;')
        if old.read_text()==previous:old.unlink()

if __name__=='__main__':main()
