"""Local setup on the PC. No web view, QR files or codes on stdout."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox, ttk

from src.jade_runtime.mobile_access import MobileAccess
from tools.jade_pycharm_runner import load_environment


def profile(config):
    conf = json.loads(config.read_text(encoding="utf-8-sig"))
    env = {"JADE_PYCHARM_PRIVATE_DIR": conf["private_dir"], "JADE_SECRETS_FILE": conf["secrets_file"]}
    load_environment(env)
    return MobileAccess(conf["private_dir"], env["JADE_MOBILE_TOKEN"],
                        env["JADE_MOBILE_OWNER_LOGIN"], env["JADE_MOBILE_PUBLIC_ORIGIN"])


def qr_image(uri, master):
    try:
        import qrcode
    except ImportError:
        sys.path.append(r"D:\Codex\tools\jade-auth")
        import qrcode
    code = qrcode.QRCode(border=4)
    code.add_data(uri)
    matrix = code.get_matrix()
    image = tk.PhotoImage(master=master, width=len(matrix), height=len(matrix))
    image.put(" ".join("{" + " ".join("#000" if bit else "#fff" for bit in row)
                       + "}" for row in matrix))
    return image.zoom(max(3, 300 // len(matrix)))


def manage(root, access):
    for child in root.winfo_children():
        child.destroy()
    bound = access.enabled()
    frame = ttk.Frame(root, padding=18)
    frame.pack()
    ttk.Label(frame, text="Authentification de Jade", font=("Segoe UI", 15, "bold")).pack()
    ttk.Label(frame, text="Association active" if bound else "Aucun téléphone associé",
              foreground="#265840").pack(pady=8)

    def revoke():
        if messagebox.askyesno("Révoquer", "Désactiver Authenticator et déconnecter les navigateurs associés ?"):
            access.revoke()
            manage(root, access)

    def start():
        salt, uri, recovery = access.prepare()
        qr = qr_image(uri, frame)
        for child in frame.winfo_children():
            child.destroy()
        ttk.Label(frame, text="1. Dans Authenticator, ajoute un compte en scannant ce QR.",
                  wraplength=410).pack()
        label = ttk.Label(frame, image=qr)
        label.image = qr
        label.pack()
        ttk.Label(frame, text="2. Note ce code de secours à usage unique hors du téléphone.").pack()
        shown = "-".join(recovery[i:i+4] for i in range(0, 32, 4))
        ttk.Label(frame, text=shown, font=("Consolas", 12, "bold")).pack(pady=6)
        ttk.Label(frame, text="3. Confirme avec les six chiffres de l’application.").pack()
        code = ttk.Entry(frame, justify="center", width=10, font=("Consolas", 14))
        code.pack(pady=6)
        status = ttk.Label(frame, foreground="#8d352c")
        status.pack()

        def verify(event=None):
            entered = code.get().strip()
            code.delete(0, "end")
            if access.enroll(salt, recovery, entered):
                manage(root, access)
                messagebox.showinfo("Jade", "Association faite. Rouvre Jade sur le téléphone. "
                                    "Attends le code suivant pour la première connexion.")
            else:
                status.configure(text="Vérifie l’heure des appareils et réessaie avec un nouveau code.")

        code.bind("<Return>", verify)
        ttk.Button(frame, text="Activer et remplacer les anciens accès", command=verify).pack(pady=6)
        ttk.Button(frame, text="Annuler sans changement", command=lambda: manage(root, access)).pack()
        code.focus_set()

    ttk.Button(frame, text="Remplacer l’association" if bound else "Associer Authenticator",
               command=start).pack(fill="x", pady=6)
    if access.path.is_file():
        ttk.Button(frame, text="Révoquer tous les accès associés", command=revoke).pack(fill="x")
    ttk.Button(frame, text="Fermer", command=root.destroy).pack(pady=(12, 0))


def main():
    root = tk.Tk()
    root.title("Jade · Accès mobile")
    root.resizable(False, False)
    root.report_callback_exception = lambda *_: messagebox.showerror(
        "Jade", "Opération impossible. Vérifie le profil privé et l’installation de qrcode sur le PC.")
    try:
        manage(root, profile(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("D:/Jade/control/control.json")))
    except Exception:
        messagebox.showerror("Jade", "Profil privé introuvable. Vérifie la configuration du contrôleur Jade.")
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
