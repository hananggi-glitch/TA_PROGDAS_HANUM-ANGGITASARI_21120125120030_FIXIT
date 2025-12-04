# gui.py
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os, time, shutil
from config import APP_TITLE, UPLOAD_DIR, ADMINS, CHAT_REFRESH_MS
import db, models, chat, queue_stack

# ensure DB and upload dir
db.init_db()
db.init_admin()                # create default admin (admin/admin123) if not exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

# UI colors / theme
BG = "#fff7fb"
CARD = "#fff0f6"
BTN = "#ff9fcf"
USER_BUBBLE = "#ffe6f2"
ADMIN_BUBBLE = "#d6f0ff"
SYSTEM_BUBBLE = "#fff7d6"

# helper to save uploaded file to UPLOAD_DIR
def save_uploaded_file(src_path):
    if not src_path:
        return ""
    try:
        os.makedirs(UPLOAD_DIR, exist_ok=True)
        dest = os.path.join(UPLOAD_DIR, os.path.basename(src_path))
        shutil.copy(src_path, dest)
        return dest
    except Exception:
        return src_path  # fallback: return original path

class App:
    def __init__(self, root):
        self.root = root
        root.title(APP_TITLE)
        root.geometry("1000x650")
        root.grid_rowconfigure(0, weight=1); root.grid_columnconfigure(0, weight=1)

        self.current_user = None
        self.current_role = None
        self.selected_file = ""
        self.report_queue = queue_stack.ReportQueue()

        self._show_welcome()

    def _clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    # ---------- Welcome ----------
    def _show_welcome(self):
        self._clear()
        frame = tk.Frame(self.root, bg=BG)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_rowconfigure(0, weight=1); frame.grid_columnconfigure(0, weight=1)

        card = tk.Frame(frame, bg=CARD, bd=2, relief="ridge", padx=30, pady=30)
        card.place(relx=0.5, rely=0.45, anchor="center")

        tk.Label(card, text="Selamat Datang di FixIt", font=("Helvetica",28,"bold"), bg=CARD).pack(pady=(0,8))
        tk.Label(card, text="Sistem Pelaporan Masalah Kampus", bg=CARD).pack(pady=(0,10))

        btnf = tk.Frame(card, bg=CARD); btnf.pack()
        tk.Button(btnf, text="Login 🔑", bg=BTN, width=16, command=self._show_login).pack(side="left", padx=8)
        tk.Button(btnf, text="Sign Up ✨", bg=BTN, width=16, command=self._show_signup).pack(side="left", padx=8)

    # ---------- Signup ----------
    def _show_signup(self):
        self._clear()
        frame = tk.Frame(self.root, bg=BG); frame.grid(row=0, column=0, sticky="nsew")
        box = tk.Frame(frame, bg=CARD, padx=20, pady=20); box.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(box, text="Buat Akun", font=("Helvetica",18,"bold"), bg=CARD).pack()
        tk.Label(box, text="Username", bg=CARD).pack(anchor="w"); self.su_user = tk.Entry(box, width=30); self.su_user.pack(pady=4)
        tk.Label(box, text="Password", bg=CARD).pack(anchor="w"); self.su_pass = tk.Entry(box, show="*", width=30); self.su_pass.pack(pady=4)
        tk.Button(box, text="Daftar", bg=BTN, width=20, command=self._do_signup).pack(pady=8)
        tk.Button(box, text="Kembali", command=self._show_welcome).pack()
        self.su_user.bind("<Return>", self._do_signup); self.su_pass.bind("<Return>", self._do_signup)

    def _do_signup(self, event=None):
        u = self.su_user.get().strip(); p = self.su_pass.get().strip()
        if not u or not p:
            messagebox.showerror("Error", "Semua field harus diisi")
            return
        # check existing
        conn = db.get_conn(); cur = conn.cursor()
        cur.execute("SELECT username FROM users WHERE username = ?", (u,))
        if cur.fetchone():
            conn.close(); messagebox.showerror("Error", "Username sudah digunakan"); return
        conn.close()
        # create user; if username matches ADMINS list, role will be admin
        role = "admin" if u in ADMINS else "user"
        models.User.create(u, p, role=role)
        messagebox.showinfo("Sukses", "Akun berhasil dibuat! Silakan login.")
        self._show_login()

    # ---------- Login ----------
    def _show_login(self):
        self._clear()
        frame = tk.Frame(self.root, bg=BG); frame.grid(row=0, column=0, sticky="nsew")
        box = tk.Frame(frame, bg=CARD, padx=20, pady=20); box.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(box, text="Login", font=("Helvetica",18,"bold"), bg=CARD).pack()
        tk.Label(box, text="Username", bg=CARD).pack(anchor="w"); self.lu_user = tk.Entry(box, width=30); self.lu_user.pack(pady=4)
        tk.Label(box, text="Password", bg=CARD).pack(anchor="w"); self.lu_pass = tk.Entry(box, show="*", width=30); self.lu_pass.pack(pady=4)
        tk.Button(box, text="Login", bg=BTN, width=20, command=self._do_login).pack(pady=8)
        tk.Button(box, text="Kembali", command=self._show_welcome).pack()
        self.lu_user.bind("<Return>", self._do_login); self.lu_pass.bind("<Return>", self._do_login)

    def _do_login(self, event=None):
        u = self.lu_user.get().strip(); p = self.lu_pass.get().strip()
        if not u or not p:
            messagebox.showerror("Error", "Semua field harus diisi"); return
        user = models.User.authenticate(u, p)
        if not user:
            messagebox.showerror("Login gagal", "Username atau password salah"); return
        self.current_user = user.username
        self.current_role = user.role
        if self.current_user in ADMINS or self.current_role == "admin":
            self._show_admin_dashboard()
        else:
            self._show_report_form()

    # ---------- Report form ----------
    def _show_report_form(self):
        self._clear()
        frame = tk.Frame(self.root, bg=BG); frame.grid(row=0, column=0, sticky="nsew")
        inner = tk.Frame(frame, bg=CARD, padx=18, pady=18); inner.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(inner, text=f"Form Pelaporan ({self.current_user})", font=("Helvetica",16,"bold"), bg=CARD).pack(pady=(0,8))

        tk.Label(inner, text="Nama", bg=CARD).pack(anchor="w"); self.f_name = tk.Entry(inner, width=50); self.f_name.pack(pady=2); self.f_name.insert(0, self.current_user)
        tk.Label(inner, text="NIM", bg=CARD).pack(anchor="w"); self.f_nim = tk.Entry(inner, width=50); self.f_nim.pack(pady=2)
        tk.Label(inner, text="Judul", bg=CARD).pack(anchor="w"); self.f_title = tk.Entry(inner, width=50); self.f_title.pack(pady=2)
        tk.Label(inner, text="Deskripsi", bg=CARD).pack(anchor="w"); self.f_desc = tk.Entry(inner, width=70); self.f_desc.pack(pady=2)

        tk.Label(inner, text="Priority", bg=CARD).pack(anchor="w", pady=(6,0))
        self.f_priority = tk.StringVar(value="Normal")
        ttk.Combobox(inner, textvariable=self.f_priority, values=["High","Normal","Low"], state="readonly", width=15).pack(pady=4)

        tk.Button(inner, text="Pilih File Bukti 📎", bg=BTN, command=self._choose_file).pack(pady=6)
        self.file_label = tk.Label(inner, text="Tidak ada file dipilih", bg=CARD); self.file_label.pack()

        btnf = tk.Frame(inner, bg=CARD); btnf.pack(pady=8)
        tk.Button(btnf, text="Kirim Laporan 💌", bg=BTN, width=18, command=self._do_submit).pack(side="left", padx=6)
        tk.Button(btnf, text="Riwayat Laporan Saya", bg=BTN, width=18, command=self._show_my_reports).pack(side="left", padx=6)
        tk.Button(inner, text="Logout", command=self._logout).pack(pady=(10,0))

    def _choose_file(self):
        p = filedialog.askopenfilename()
        if p:
            self.selected_file = p
            self.file_label.config(text=os.path.basename(p))

    def _do_submit(self):
        nama = self.f_name.get().strip()
        nim = self.f_nim.get().strip()
        title = self.f_title.get().strip()
        desc = self.f_desc.get().strip()
        prio = self.f_priority.get() or "Normal"

        # VALIDASI NIM HARUS ANGKA
        if not nim.isdigit():
            messagebox.showerror("Input Error", "NIM harus berupa angka!")
            return  # stop kirim

        if not (nama and nim and title and desc):
            messagebox.showerror("Error", "Semua field kecuali bukti harus diisi")
            return

        saved = save_uploaded_file(self.selected_file)
        rid = models.save_report(self.current_user, nama, nim, title, desc, saved, priority=prio)

        self.report_queue.enqueue(rid)
        models.add_chat(rid, "system", f"Laporan baru dibuat: {title} (Priority: {prio})")
        messagebox.showinfo("Sukses", f"Laporan terkirim! ID: {rid}")
        self.selected_file = ""
        self._show_report_form()


    # ---------- My reports ----------
    def _show_my_reports(self):
        self._clear()
        frame = tk.Frame(self.root, bg=BG); frame.grid(row=0, column=0, sticky="nsew")
        header = tk.Frame(frame, bg=CARD, padx=10, pady=6); header.place(relx=0.5, rely=0.02, anchor="n")
        tk.Label(header, text=f"Riwayat Laporan - {self.current_user}", font=("Helvetica",16,"bold"), bg=CARD).pack()

        cols = ("id","nama","nim","title","description","evidence","status","priority")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=14)
        for c in cols:
            tree.heading(c, text=c); tree.column(c, width=120)
        tree.place(relx=0.5, rely=0.12, anchor="n", width=920)

        rows = models.fetch_reports_by_user(self.current_user)
        for r in rows:
            tree.insert("", "end", values=(r["id"], r["nama"], r["nim"], r["title"], r["description"], r["evidence_path"], r["status"], r["priority"]))

        ctrl = tk.Frame(frame, bg=CARD); ctrl.place(relx=0.5, rely=0.84, anchor="s")
        def open_chat():
            sel = tree.selection()
            if not sel:
                messagebox.showerror("Error", "Pilih laporan dulu"); return
            rid = tree.item(sel[0])["values"][0]; title = tree.item(sel[0])["values"][3]
            self._open_chat_window(rid, title)
        tk.Button(ctrl, text="Buka Chat", bg=BTN, command=open_chat).grid(row=0, column=0, padx=6)
        tk.Button(ctrl, text="Kembali", bg=BTN, command=self._show_report_form).grid(row=0, column=1, padx=6)
    

    # ---------- Chat window ----------
    def _open_chat_window(self, report_id, title):
        top = tk.Toplevel(self.root); top.title(f"Chat - Laporan {report_id}"); top.geometry("600x500")
        chat_area = tk.Text(top, state="disabled", wrap="word"); chat_area.pack(fill="both", expand=True, padx=8, pady=6)
        entry_frame = tk.Frame(top); entry_frame.pack(fill="x", padx=8, pady=6)
        entry = tk.Entry(entry_frame); entry.pack(side="left", fill="x", expand=True, padx=(0,6))
        send_btn = tk.Button(entry_frame, text="Kirim", width=10)
        send_btn.pack(side="right")

        def refresh():
            msgs = models.fetch_chat(report_id)
            chat_area.config(state="normal"); chat_area.delete("1.0", "end")
            for m in msgs:
                sender = m["sender"]; txt = m["message"]; ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m["ts"]))
                if sender == "system":
                    chat_area.insert("end", f"[{ts}] [System] {txt}\n", ("system",))
                elif sender == self.current_user:
                    chat_area.insert("end", f"[{ts}] You: {txt}\n", ("you",))
                elif sender in ADMINS or sender == "admin":
                    chat_area.insert("end", f"[{ts}] Admin: {txt}\n", ("admin",))
                else:
                    chat_area.insert("end", f"[{ts}] {sender}: {txt}\n", ("other",))
            chat_area.tag_config("you", background=USER_BUBBLE)
            chat_area.tag_config("admin", background=ADMIN_BUBBLE)
            chat_area.tag_config("system", background=SYSTEM_BUBBLE)
            chat_area.tag_config("other", background="#f0f0f0")
            chat_area.config(state="disabled"); chat_area.see("end")
            top.after(CHAT_REFRESH_MS, refresh)

        def do_send(event=None):
            msg = entry.get().strip()
            if not msg: return
            sender = "admin" if self.current_role == "admin" else self.current_user
            models.add_chat(report_id, sender, msg)
            entry.delete(0, "end")
            refresh()

        send_btn.config(command=do_send); entry.bind("<Return>", do_send)
        refresh()

    # ---------- Admin dashboard ----------
    def _show_admin_dashboard(self):
        self._clear()
        frame = tk.Frame(self.root, bg=BG); frame.grid(row=0, column=0, sticky="nsew")
        header = tk.Frame(frame, bg=CARD, padx=10, pady=8); header.place(relx=0.5, rely=0.02, anchor="n")
        tk.Label(header, text="Admin Dashboard", font=("Helvetica",16,"bold"), bg=CARD).pack()

        ctrl = tk.Frame(frame, bg=CARD); ctrl.place(relx=0.02, rely=0.02, anchor="w")
        tk.Label(ctrl, text="Filter Priority:", bg=CARD).grid(row=0, column=0, padx=4)
        priority_filter = tk.StringVar(value="All")
        ttk.Combobox(ctrl, textvariable=priority_filter, values=["All","High","Normal","Low"], state="readonly", width=10).grid(row=0, column=1)

        cols = ("id","reporter","nama","nim","title","description","evidence","status","priority")
        tree = ttk.Treeview(frame, columns=cols, show="headings", height=14)
        for c in cols: tree.heading(c, text=c); tree.column(c, width=110)
        tree.place(relx=0.5, rely=0.12, anchor="n", width=920)

        def refresh():
            for i in tree.get_children(): tree.delete(i)
            sel = priority_filter.get()
            rows = models.fetch_all_reports()
            for r in rows:
                if sel == "All" or r["priority"] == sel:
                    tree.insert("", "end", values=(r["id"], r["reporter_username"], r["nama"], r["nim"], r["title"], r["description"], r["evidence_path"], r["status"], r["priority"]))
        refresh()

        def apply_update():
            sel = tree.selection()
            if not sel: messagebox.showerror("Error", "Pilih laporan dulu"); return
            rid = tree.item(sel[0])["values"][0]
            top = tk.Toplevel(self.root); top.title("Update Status"); top.geometry("300x130")
            tk.Label(top, text="Pilih status:").pack(pady=6)
            svar = tk.StringVar(value="Sedang Diproses")
            ttk.Combobox(top, textvariable=svar, values=["Menunggu","Sedang Diproses","Selesai"], state="readonly").pack(pady=6)
            def save():
                models.update_report_status(rid, svar.get())
                models.add_chat(rid, "system", f"Status diubah: {svar.get()}")
                top.destroy(); refresh()
            tk.Button(top, text="Simpan", command=save).pack(pady=6)

        def open_chat():
            sel = tree.selection()
            if not sel: messagebox.showerror("Error", "Pilih laporan dulu"); return
            rid = tree.item(sel[0])["values"][0]; title = tree.item(sel[0])["values"][4]
            # let admin send as 'admin'
            prev_role = self.current_role; prev_user = self.current_user
            self.current_role = "admin"; self.current_user = "admin"
            self._open_chat_window(rid, title)
            self.current_role = prev_role; self.current_user = prev_user

        def delete_sel():
            sel = tree.selection()
            if not sel: messagebox.showerror("Error", "Pilih laporan dulu"); return
            rid = tree.item(sel[0])["values"][0]
            row = models.find_report_by_id(rid)
            if row and row["status"] != "Selesai":
                messagebox.showerror("Error", "Hanya laporan dengan status 'Selesai' dapat dihapus"); return
            models.delete_report(rid); refresh()

        btnf = tk.Frame(frame, bg=CARD); btnf.place(relx=0.5, rely=0.84, anchor="s")
        tk.Button(btnf, text="Refresh", bg=BTN, command=refresh).grid(row=0, column=0, padx=6)
        tk.Button(btnf, text="Update Status", bg=BTN, command=apply_update).grid(row=0, column=1, padx=6)
        tk.Button(btnf, text="Open Chat", bg=BTN, command=open_chat).grid(row=0, column=2, padx=6)
        tk.Button(btnf, text="Hapus (Selesai)", bg=BTN, command=delete_sel).grid(row=0, column=3, padx=6)
        tk.Button(btnf, text="Logout", bg=BTN, command=self._logout).grid(row=0, column=4, padx=6)

        priority_filter.trace_add("write", lambda *args: refresh())

    def _logout(self):
        self.current_user = None; self.current_role = None; self.selected_file = ""
        self._show_welcome()
