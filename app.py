import os, json, secrets, string, webbrowser
from pathlib import Path
from tkinter import messagebox, simpledialog, filedialog
import customtkinter as c
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(os.getenv("LOCALAPPDATA", str(Path.home()))) / "AltDesk"
ROOT.mkdir(parents=True, exist_ok=True)
FILE = ROOT / "vault.bin"
MAGIC = b"ALTD1"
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
        self.withdraw()
        self.title("AltDesk 1.0")
        self.geometry("850x620")
        self.password=simpledialog.askstring("AltDesk","Enter master password (12+ characters for a new vault)",show="*",parent=self)
        if not self.password: self.destroy(); return
        try:
            if FILE.exists(): self.rows=decrypt(FILE.read_bytes(),self.password)
            else:
                if len(self.password)<12: raise ValueError("Use at least 12 characters")
                if simpledialog.askstring("AltDesk","Confirm master password",show="*",parent=self)!=self.password: raise ValueError("Passwords do not match")
                self.rows=[]; self.save()
        except Exception as exc:
            detail = str(exc) if isinstance(exc, (ValueError, OSError)) else type(exc).__name__
            messagebox.showerror("AltDesk","Could not unlock or create vault: "+detail,parent=self); self.destroy(); return
        self.deiconify()
        c.CTkLabel(self,text="AltDesk",font=("Segoe UI",30,"bold")).pack(pady=14)
        self.user=c.CTkEntry(self,placeholder_text="Username",width=350); self.user.pack(pady=4)
        self.pw=c.CTkEntry(self,placeholder_text="Password",show="*",width=350); self.pw.pack(pady=4)
        self.pc=c.CTkOptionMenu(self,values=["Unassigned","Main PC","Mini PC","AMD PC"]); self.pc.pack(pady=4)
        bar=c.CTkFrame(self); bar.pack(pady=8)
        for title,fn in [("Generate",self.generate),("Open signup",lambda:webbrowser.open("https://www.roblox.com/")),("Save account",self.add),("Backup",self.backup)]:
            c.CTkButton(bar,text=title,command=fn,fg_color="#7044ad",width=120).pack(side="left",padx=4,pady=6)
        self.search=c.CTkEntry(self,placeholder_text="Search accounts",width=350); self.search.pack(pady=5)
        self.search.bind("<KeyRelease>",lambda e:self.refresh())
        self.list=c.CTkScrollableFrame(self); self.list.pack(fill="both",expand=True,padx=20,pady=10)
        self.refresh()
        self.ready=True
    def save(self):
        tmp=FILE.with_suffix(".tmp"); tmp.write_bytes(encrypt(self.rows,self.password)); os.replace(tmp,FILE)
    def generate(self):
        self.user.delete(0,"end"); self.user.insert(0,"Alt"+"".join(secrets.choice(string.ascii_letters+string.digits) for _ in range(12)))
        self.pw.delete(0,"end"); self.pw.insert(0,"".join(secrets.choice(string.ascii_letters+string.digits+"!@#$%") for _ in range(24)))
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
        dest=filedialog.asksaveasfilename(defaultextension=".bin",initialfile="altdesk-backup.bin")
        if dest: Path(dest).write_bytes(FILE.read_bytes())
    def refresh(self):
        for w in self.list.winfo_children(): w.destroy()
        for r in self.rows:
            if self.search.get().lower() not in r["username"].lower(): continue
            row=c.CTkFrame(self.list); row.pack(fill="x",pady=3)
            c.CTkLabel(row,text=r["username"]+"  |  "+r["pc"]).pack(side="left",padx=8)
            for label,field in [("Copy user","username"),("Copy password","password")]:
                c.CTkButton(row,text=label,width=100,command=lambda r=r,f=field:self.copy(r[f])).pack(side="right",padx=3,pady=5)
if __name__=="__main__":
    app=App()
    if app.ready:
        app.mainloop()
