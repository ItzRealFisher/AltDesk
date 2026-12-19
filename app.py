import os, json, secrets, string, webbrowser, logging, threading, urllib.request, re, sys, hashlib, subprocess, tempfile
from pathlib import Path
from tkinter import messagebox, simpledialog, filedialog
import customtkinter as c
import win32crypt
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "AltDesk"
ROOT.mkdir(parents=True, exist_ok=True)
FILE = ROOT / "vault.dpapi"
LEGACY = ROOT / "vault.bin"
MAGIC = b"ALTD1"
VERSION = "1.3.5"
logging.basicConfig(filename=ROOT / "startup.log", level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
def key(password, salt):
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(password.encode())
def decrypt(raw, password):
    if raw[:5] != MAGIC: raise ValueError("Invalid vault")
    return json.loads(AESGCM(key(password,raw[5:21])).decrypt(raw[21:33],raw[33:],MAGIC))
def encrypt(rows,password):
    salt,nonce=secrets.token_bytes(16),secrets.token_bytes(12)
    return MAGIC+salt+nonce+AESGCM(key(password,salt)).encrypt(nonce,json.dumps(rows).encode(),MAGIC)
c.set_appearance_mode("dark")
c.set_default_color_theme("dark-blue")
class App(c.CTk):
    def __init__(self):
        super().__init__()
        self.ready=False
        self.closing=False
        self.protocol("WM_DELETE_WINDOW",self.close_app)
        self.title("AltDesk "+VERSION)
        self.geometry("900x680")
        self.update_idletasks()
        self.gate=c.CTkLabel(self,text="Checking for updates...",font=("Segoe UI",22)); self.gate.pack(pady=40)
        self.after(150,lambda:self.check_updates(silent=True))
    def close_app(self):
        if self.closing: return
        self.closing=True
        self.quit()
    def open_dashboard(self):
        if not self.ready and not self.closing:
            self.gate.destroy()
            self.unlock()
    def unlock(self):
        try:
            if FILE.exists():
                self.rows=json.loads(win32crypt.CryptUnprotectData(FILE.read_bytes(),None,None,None,0)[1])
            else:
                self.rows=[]
                if LEGACY.exists() and messagebox.askyesno("AltDesk","Import your old encrypted vault? This requires the old password once."):
                    old=simpledialog.askstring("Migration","Old master password",show="*",parent=self)
                    if old: self.rows=decrypt(LEGACY.read_bytes(),old)
                self.save()
        except Exception:
            logging.exception("Vault load failed")
            messagebox.showerror("AltDesk","Could not load vault. Existing data was not overwritten. See startup.log.")
            self.close_app()
            return
        self.deiconify()
        c.CTkLabel(self,text="AltDesk",font=("Segoe UI",30,"bold")).pack(pady=14)
        settings=c.CTkFrame(self); settings.pack(pady=4)
        try:
            prefs=json.loads((ROOT/"preferences.json").read_text(encoding="utf-8"))
            if not isinstance(prefs,dict): prefs={}
        except (OSError,ValueError): prefs={}
        self.prefix=c.CTkEntry(settings,placeholder_text="Username prefix",width=180); self.prefix.pack(side="left",padx=4); self.prefix.insert(0,str(prefs.get("prefix","Alt")))
        self.digits=c.CTkOptionMenu(settings,values=["2","3","4","5","6"],width=80); self.digits.pack(side="left",padx=4); self.digits.set(prefs.get("digits") if prefs.get("digits") in ["2","3","4","5","6"] else "4")
        self.length=c.CTkOptionMenu(settings,values=["16","20","24","32"],width=80); self.length.pack(side="left",padx=4); self.length.set(prefs.get("length") if prefs.get("length") in ["16","20","24","32"] else "24")
        self.prefix.bind("<KeyRelease>",lambda e:self.save_preferences())
        self.digits.configure(command=lambda v:self.save_preferences())
        self.length.configure(command=lambda v:self.save_preferences())
        self.user=c.CTkEntry(self,placeholder_text="Username",width=350); self.user.pack(pady=4)
        self.pw=c.CTkEntry(self,placeholder_text="Password",show="*",width=350); self.pw.pack(pady=4)
        credentials=c.CTkFrame(self); credentials.pack(pady=4)
        c.CTkButton(credentials,text="Copy username",command=lambda:self.copy(self.user.get()),width=125).pack(side="left",padx=4,pady=4)
        c.CTkButton(credentials,text="Copy password",command=lambda:self.copy(self.pw.get()),width=125).pack(side="left",padx=4,pady=4)
        c.CTkButton(credentials,text="Show / hide",command=lambda:self.pw.configure(show="" if self.pw.cget("show") else "*"),width=100).pack(side="left",padx=4,pady=4)
        self.pc=c.CTkOptionMenu(self,values=["Unassigned","Main PC","Mini PC","AMD PC"]); self.pc.pack(pady=4)
        bar=c.CTkFrame(self); bar.pack(pady=8)
        for title,fn in [("Generate",self.generate),("Sign In",self.open_signin),("Sign Up",lambda:self.open_signin(True)),("Save account",self.add),("Backup",self.backup)]:
            c.CTkButton(bar,text=title,command=fn,fg_color="#7044ad",width=120).pack(side="left",padx=4,pady=6)
        self.search=c.CTkEntry(self,placeholder_text="Search accounts",width=350); self.search.pack(pady=5)
        self.search.bind("<KeyRelease>",lambda e:self.refresh())
        self.list=c.CTkScrollableFrame(self); self.list.pack(fill="both",expand=True,padx=20,pady=10)
        self.refresh()
        self.ready=True
        c.CTkButton(self,text="Open RoPilot",command=self.open_ropilot).pack(pady=4)
        logging.info("Dashboard ready")
        c.CTkButton(self,text="Check for updates",command=self.check_updates).pack(pady=5)
    def open_signin(self,signup=False):
        if getattr(self,"browser_process",None) and self.browser_process.poll() is None:
            messagebox.showinfo("AltDesk","The Roblox sign-in window is already open.")
            return
        env=os.environ.copy()
        env["PYINSTALLER_RESET_ENVIRONMENT"]="1"
        args=[sys.executable] if getattr(sys,"frozen",False) else [sys.executable,str(Path(__file__).resolve())]
        try:
            self.browser_process=subprocess.Popen(args+["--signup" if signup else "--signin"],env=env)
        except OSError:
            logging.exception("Sign-in window launch failed")
            messagebox.showerror("AltDesk","Could not open sign-in window. See startup.log.")
    def open_ropilot(self):
        config=ROOT/"ropilot-path.txt"
        path=config.read_text().strip() if config.exists() else ""
        if not path or not Path(path).is_file():
            path=filedialog.askopenfilename(title="Select RoPilot executable",filetypes=[("Windows executable","*.exe")])
            if not path: return
            config.write_text(path)
        try: os.startfile(path)
        except OSError: messagebox.showerror("AltDesk","Could not launch RoPilot.")
    def check_updates(self,silent=False):
        if self.closing or getattr(self,"checking",False): return
        self.checking=True
        def worker():
            try:
                with urllib.request.urlopen("https://api.github.com/repos/ItzRealFisher/AltDesk/releases/latest",timeout=15) as response:
                    release=json.load(response)
                tag=release["tag_name"]
                if not re.fullmatch(r"v?\d+\.\d+\.\d+",tag): raise ValueError("Invalid version")
                newer=tuple(map(int,tag.lstrip("v").split(".")))>tuple(map(int,VERSION.split(".")))
                self.after(0,lambda:self.offer_update(release,tag,newer,silent))
            except Exception:
                self.checking=False
                logging.exception("Update check failed")
                if not self.ready: self.after(0,self.open_dashboard)
                elif not silent: self.after(0,lambda:messagebox.showinfo("AltDesk","No release available or update check failed."))

        threading.Thread(target=worker,daemon=True).start()
    def offer_update(self,release,tag,newer,silent):
        if self.closing: return
        self.checking=False
        if not newer:
            if not self.ready: self.open_dashboard()
            if not silent: messagebox.showinfo("AltDesk","You are up to date! Version "+VERSION)
            return
        if not getattr(sys,"frozen",False):
            webbrowser.open("https://github.com/ItzRealFisher/AltDesk/releases/latest")
            return
        if not messagebox.askyesno("AltDesk","Update "+tag+" is available. Install now?"):
            if not self.ready: self.open_dashboard()
            return
        self.checking=True
        def worker():
            try:
                base="https://github.com/ItzRealFisher/AltDesk/releases/download/"+tag+"/"
                assets={a["name"]:a for a in release["assets"]}
                asset=assets["AltDesk.exe"]
                if asset["browser_download_url"]!=base+"AltDesk.exe": raise ValueError("Unexpected asset URL")
                digest=asset.get("digest") or ""
                if not re.fullmatch(r"sha256:[0-9a-f]{64}",digest): raise ValueError("Missing GitHub asset digest")
                exe=Path(sys.executable).resolve()
                folder=Path(tempfile.mkdtemp(prefix="altdesk-update-"))
                staged=folder/"AltDesk.exe"
                h=hashlib.sha256()
                with urllib.request.urlopen(base+"AltDesk.exe",timeout=60) as response, staged.open("wb") as out:
                    while True:
                        chunk=response.read(1024*1024)
                        if not chunk: break
                        out.write(chunk); h.update(chunk)
                if h.hexdigest()!=digest[7:]: raise ValueError("Checksum mismatch")
                script=folder/"install.ps1"
                script.write_text("""param([int]$OldPid,[string]$Target,[string]$Staged)
$ErrorActionPreference = 'Stop'
$log = Join-Path $env:LOCALAPPDATA "AltDesk/startup.log"
Add-Content -LiteralPath $log -Value "Installer started"
Wait-Process -Id $OldPid -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3
$backup = $Target + '.previous'
try {
 Copy-Item -LiteralPath $Target -Destination $backup -Force
 for ($i=0; $i -lt 30; $i++) {
  try { Copy-Item -LiteralPath $Staged -Destination $Target -Force -ErrorAction Stop; break }
  catch { if ($i -eq 29) { throw }; Start-Sleep -Seconds 1 }
 }
 Add-Content -LiteralPath $log -Value "Replacement completed"
 Start-Process -FilePath $Target -WorkingDirectory (Split-Path -Parent $Target)
} catch {
 if (Test-Path -LiteralPath $backup) { Copy-Item -LiteralPath $backup -Destination $Target -Force }
 Add-Content -LiteralPath (Join-Path $env:LOCALAPPDATA 'AltDesk/startup.log') -Value $_.Exception.Message
 Start-Process -FilePath $Target
}
""",encoding="utf-8")
                self.after(0,lambda:self.install_update(script,exe,staged))
            except Exception:
                logging.exception("Update download failed")
                self.after(0,lambda:self.update_failed(release,tag))
        threading.Thread(target=worker,daemon=True).start()
    def update_failed(self,release,tag):
        self.checking=False
        if self.closing: return
        if messagebox.askretrycancel("AltDesk","Update failed. See startup.log. Retry?"):
            self.offer_update(release,tag,True,False)
        elif not self.ready: self.open_dashboard()
    def install_update(self,script,exe,staged):
        if self.closing: return
        env=os.environ.copy()
        for name in list(env):
            if name.startswith("_PYI_") or name=="_MEIPASS2": env.pop(name,None)
        env["PYINSTALLER_RESET_ENVIRONMENT"]="1"
        logging.info("Launching installer for %s",exe)
        with (ROOT/"installer.log").open("ab") as log:
            subprocess.Popen(["powershell.exe","-NoProfile","-NonInteractive","-ExecutionPolicy","RemoteSigned","-File",str(script),str(os.getpid()),str(exe),str(staged)],creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),env=env,stdout=log,stderr=log,cwd=str(script.parent))
        self.close_app()
    def report_callback_exception(self,typ,value,tb):
        logging.error("UI callback failed",exc_info=(typ,value,tb))
        messagebox.showerror("AltDesk","Unexpected error. See startup.log in "+str(ROOT))
    def save(self):
        tmp=FILE.with_suffix(".tmp"); tmp.write_bytes(win32crypt.CryptProtectData(json.dumps(self.rows).encode(),"AltDesk",None,None,None,0)); os.replace(tmp,FILE)
    def save_preferences(self):
        try:
            (ROOT/"preferences.json").write_text(json.dumps(dict(prefix=self.prefix.get(),digits=self.digits.get(),length=self.length.get())),encoding="utf-8")
        except OSError: logging.exception("Preferences save failed")
    def generate(self):
        self.save_preferences()
        self.user.delete(0,"end"); self.user.insert(0,(self.prefix.get().strip() or "Alt")[:20-int(self.digits.get())]+"".join(secrets.choice(string.digits) for _ in range(int(self.digits.get()))))
        self.pw.delete(0,"end"); self.pw.insert(0,"".join(secrets.choice(string.ascii_letters+string.digits+"!@#$%") for _ in range(int(self.length.get()))))
    def add(self):
        u,p=self.user.get().strip(),self.pw.get()
        if not u or not p: return
        if any(r["username"].lower()==u.lower() for r in self.rows): messagebox.showwarning("AltDesk","Username already saved"); return
        self.rows.append(dict(username=u,password=p,pc=self.pc.get()))
        try: self.save()
        except Exception: self.rows.pop(); messagebox.showerror("AltDesk","Save failed"); return
        self.user.delete(0,"end"); self.pw.delete(0,"end"); self.refresh()
    def copy(self,value):
        self.clipboard_clear(); self.clipboard_append(value)
        def clear():
            try:
                if self.clipboard_get()==value: self.clipboard_clear()
            except Exception: pass
        self.after(30000,clear)
    def backup(self):
        dest=filedialog.asksaveasfilename(defaultextension=".dpapi",initialfile="altdesk-backup.dpapi")
        if dest: Path(dest).write_bytes(FILE.read_bytes())
    def remove(self,r):
        if not messagebox.askyesno("AltDesk","Remove "+r["username"]+"?"): return
        index=self.rows.index(r); self.rows.pop(index)
        try: self.save()
        except Exception:
            self.rows.insert(index,r); messagebox.showerror("AltDesk","Save failed"); return
        self.refresh()
    def edit(self,r):
        name=simpledialog.askstring("Edit account","Username",initialvalue=r["username"],parent=self)
        if not name or not name.strip(): return
        name=name.strip()
        if any(x is not r and x["username"].lower()==name.lower() for x in self.rows):
            messagebox.showwarning("AltDesk","Username already saved"); return
        note=simpledialog.askstring("Edit account","Notes",initialvalue=r.get("notes",""),parent=self)
        if note is None: return
        pc=simpledialog.askstring("Edit account","PC assignment",initialvalue=r.get("pc","Unassigned"),parent=self)
        if pc is None: return
        profile=simpledialog.askstring("Edit account","Roblox numeric user ID (optional)",initialvalue=r.get("profile_id",""),parent=self)
        if profile is None: return
        if profile and not re.fullmatch(r"[0-9]+",profile):
            messagebox.showwarning("AltDesk","Enter a numeric user ID"); return
        old=r.copy(); r.update(username=name,notes=note,pc=pc,profile_id=profile)
        try: self.save()
        except Exception:
            r.clear(); r.update(old); messagebox.showerror("AltDesk","Save failed"); return
        self.refresh()
    def refresh(self):
        for w in self.list.winfo_children(): w.destroy()
        for r in self.rows:
            if self.search.get().lower() not in r["username"].lower(): continue
            row=c.CTkFrame(self.list); row.pack(fill="x",pady=3)
            c.CTkLabel(row,text=r["username"]+"  |  "+r["pc"]).pack(side="left",padx=8)
            if r.get("profile_id") and re.fullmatch(r"[0-9]+",r["profile_id"]):
                c.CTkButton(row,text="Profile",width=65,command=lambda r=r:webbrowser.open("https://www.roblox.com/users/"+r["profile_id"]+"/profile")).pack(side="right",padx=3)
            c.CTkButton(row,text="Edit",width=55,command=lambda r=r:self.edit(r)).pack(side="right",padx=3)
            c.CTkButton(row,text="Delete",width=60,command=lambda r=r:self.remove(r)).pack(side="right",padx=3)
            for label,field in [("Copy user","username"),("Copy password","password")]:
                c.CTkButton(row,text=label,width=100,command=lambda r=r,f=field:self.copy(r[f])).pack(side="right",padx=3,pady=5)
if __name__=="__main__":
    if "--signin" in sys.argv or "--signup" in sys.argv:
        try:
            import webview
            webview.create_window("AltDesk - Roblox "+("sign-up" if "--signup" in sys.argv else "sign-in"),"https://www.roblox.com/"+("signup" if "--signup" in sys.argv else "login"),width=1000,height=760,min_size=(640,480),confirm_close=False)
            webview.start(gui="edgechromium",private_mode=True)
        except Exception:
            logging.exception("Embedded sign-in failed")
            import tkinter as tk
            root=tk.Tk(); root.withdraw()
            messagebox.showerror("AltDesk","Embedded browser could not start. Check Microsoft Edge WebView2 Runtime and startup.log.")
            root.destroy()
    else:
        app=App()
        app.mainloop()
