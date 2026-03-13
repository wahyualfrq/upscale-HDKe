import os
import subprocess
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
from tkinter import ttk

class UpscalerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("HDKe - AI Image Upscaler GUI")
        self.root.geometry("600x550")
        self.root.resizable(False, False)
        
        # Set default paths to 'input' and 'hasil'
        self.base_dir = os.path.dirname(os.path.abspath(__file__))
        self.default_input = os.path.join(self.base_dir, "input")
        self.default_output = os.path.join(self.base_dir, "hasil")
        
        # Pastikan folder input dan hasil ada
        os.makedirs(self.default_input, exist_ok=True)
        os.makedirs(self.default_output, exist_ok=True)
        
        self.setup_ui()

    def setup_ui(self):
        style = ttk.Style()
        style.theme_use('clam')
        
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Title Label
        title_label = tk.Label(main_frame, text="Real-ESRGAN Auto Upscaler", font=("Helvetica", 16, "bold"))
        title_label.pack(pady=(0, 20))
        
        # --- INPUT SECTION ---
        input_frame = tk.Frame(main_frame)
        input_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(input_frame, text="Input Folder:", width=12, anchor="w", font=("Helvetica", 10)).pack(side=tk.LEFT)
        self.input_var = tk.StringVar(value=self.default_input)
        tk.Entry(input_frame, textvariable=self.input_var, width=40, font=("Helvetica", 10)).pack(side=tk.LEFT, padx=(5, 5))
        tk.Button(input_frame, text="Browse", command=self.browse_input, width=8).pack(side=tk.LEFT)
        
        # --- OUTPUT SECTION ---
        output_frame = tk.Frame(main_frame)
        output_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(output_frame, text="Hasil Folder:", width=12, anchor="w", font=("Helvetica", 10)).pack(side=tk.LEFT)
        self.output_var = tk.StringVar(value=self.default_output)
        tk.Entry(output_frame, textvariable=self.output_var, width=40, font=("Helvetica", 10)).pack(side=tk.LEFT, padx=(5, 5))
        tk.Button(output_frame, text="Browse", command=self.browse_output, width=8).pack(side=tk.LEFT)
        
        # --- WORKERS SECTION ---
        workers_frame = tk.Frame(main_frame)
        workers_frame.pack(fill=tk.X, pady=5)
        
        tk.Label(workers_frame, text="Workers:", width=12, anchor="w", font=("Helvetica", 10)).pack(side=tk.LEFT)
        self.workers_var = tk.StringVar(value="2")
        ttk.Combobox(workers_frame, textvariable=self.workers_var, values=["1", "2", "4", "8"], width=5, state="readonly").pack(side=tk.LEFT, padx=(5, 5))
        tk.Label(workers_frame, text="(Threads untuk processing)", font=("Helvetica", 9, "italic"), fg="gray").pack(side=tk.LEFT)

        # --- SEPARATOR ---
        ttk.Separator(main_frame, orient='horizontal').pack(fill='x', pady=15)
        
        # --- BUTTON SECTION ---
        self.process_btn = tk.Button(main_frame, text="Mulai Proses (Download Hasil)", font=("Helvetica", 12, "bold"), 
                                     bg="#28a745", fg="white", activebackground="#218838", 
                                     activeforeground="white", command=self.start_processing, height=2)
        self.process_btn.pack(fill=tk.X, pady=(5, 10))
        
        # --- STATUS LABEL ---
        self.status_var = tk.StringVar(value="Siap. Taruh gambar di input, lalu klik Mulai Proses.")
        self.status_label = tk.Label(main_frame, textvariable=self.status_var, font=("Helvetica", 10, "italic"), fg="blue")
        self.status_label.pack()

        # --- LOG TEXT AREA ---
        log_frame = tk.Frame(main_frame)
        log_frame.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
        tk.Label(log_frame, text="Terminal Output:", font=("Helvetica", 10)).pack(anchor="w")
        self.log_text = scrolledtext.ScrolledText(log_frame, width=70, height=10, state=tk.DISABLED, bg="#1e1e1e", fg="#00ff00", font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True)

    def append_log(self, text):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, text)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def browse_input(self):
        folder = filedialog.askdirectory(initialdir=self.input_var.get(), title="Select Input Folder")
        if folder:
            self.input_var.set(folder)

    def browse_output(self):
        folder = filedialog.askdirectory(initialdir=self.output_var.get(), title="Select Hasil Folder")
        if folder:
            self.output_var.set(folder)

    def start_processing(self):
        input_path = self.input_var.get()
        output_path = self.output_var.get()
        workers = self.workers_var.get()
        
        if not os.path.exists(input_path):
            messagebox.showerror("Error", "Folder Input tidak ditemukan!")
            return
            
        # Mengecek apakah ada gambar di dalam folder input
        valid_exts = {'.jpg', '.jpeg', '.png'}
        images = [f for f in os.listdir(input_path) if os.path.splitext(f)[1].lower() in valid_exts]
        
        if not images:
            messagebox.showwarning("Peringatan", "Tidak ada gambar (jpg, jpeg, png) di folder Input!")
            return
            
        # UI updates before starting thread
        self.process_btn.config(state=tk.DISABLED, text="Memproses... Harap Tunggu", bg="#6c757d")
        self.status_var.set(f"Sedang memproses {len(images)} gambar...")
        self.status_label.config(fg="orange")
        self.clear_log()
        
        # Run subprocess in a separate thread to keep UI responsive
        thread = threading.Thread(target=self.run_upscale_script, args=(input_path, output_path, workers))
        thread.daemon = True
        thread.start()

    def run_upscale_script(self, input_path, output_path, workers):
        script_path = os.path.join(self.base_dir, "upscale.py")
        
        if not os.path.exists(script_path):
            self.root.after(0, self.update_ui_error, f"File {script_path} tidak ditemukan!")
            return
            
        cmd = [
            "python", "-u", script_path,
            "-i", input_path,
            "-o", output_path,
            "-w", workers
        ]
        
        try:
            # Menggunakan CREATE_NO_WINDOW agar console subprocess tidak muncul mengganggu GUI di Windows
            creationflags = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, creationflags=creationflags)
            
            output_log = ""
            for line in process.stdout:
                output_log += line
                self.root.after(0, self.append_log, line)
                
            process.wait()
            
            if process.returncode == 0:
                self.root.after(0, self.update_ui_success)
            else:
                self.root.after(0, self.update_ui_error, f"Proses gagal:\n\n{output_log}")
                
        except Exception as e:
            self.root.after(0, self.update_ui_error, str(e))

    def update_ui_success(self):
        self.process_btn.config(state=tk.NORMAL, text="Mulai Proses (Download Hasil)", bg="#28a745")
        self.status_var.set("Berhasil! Hasil gambar (download) tersimpan di folder Hasil.")
        self.status_label.config(fg="green")
        messagebox.showinfo("Sukses", "Upscale gambar berhasil diselesaikan! Hasil ada di folder Hasil.")

    def update_ui_error(self, error_msg):
        self.process_btn.config(state=tk.NORMAL, text="Mulai Proses (Download Hasil)", bg="#28a745")
        self.status_var.set("Terjadi Kesalahan.")
        self.status_label.config(fg="red")
        messagebox.showerror("Error", f"Terjadi kesalahan saat proses upscaling:\n\n{error_msg}")

if __name__ == "__main__":
    root = tk.Tk()
    app = UpscalerGUI(root)
    root.mainloop()
