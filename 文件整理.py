# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from pathlib import Path
import shutil
import datetime
import threading
import sys
import os
import json
import hashlib
import windnd  # 请确保执行了 pip install windnd

# ===================== 路径与配置管理 =====================
BASE_DIR = Path(sys.argv[0]).resolve().parent
CONFIG_FILE = BASE_DIR / "整理规则.json"
LOG_FILE = BASE_DIR / "整理记录.log"

DEFAULT_RULES = {
    "文档": ".txt, .doc, .docx, .pdf, .xls, .xlsx, .ppt, .pptx, .csv",
    "压缩包": ".zip, .7z, .rar, .tar, .gz",
    "图片": ".jpg, .jpeg, .png, .gif, .bmp, .webp, .svg, .ico",
    "视频": ".mp4, .mkv, .avi, .mov, .flv, .wmv",
    "音乐": ".mp3, .wav, .flac, .ogg, .m4a",
    "安装包": ".exe, .msi, .deb, .apk"
}

# ===================== 文件信息获取工具 =====================
def get_file_hash(path):
    """计算文件的MD5值"""
    hash_md5 = hashlib.md5()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except:
        return "无法读取"

def get_file_info(path):
    """获取文件的大小、修改时间和哈希"""
    stats = path.stat()
    size = f"{stats.st_size / 1024:.2f} KB"
    mtime = datetime.datetime.fromtimestamp(stats.st_mtime).strftime('%Y-%m-%d %H:%M:%S')
    md5 = get_file_hash(path)
    return f"📅 修改时间: {mtime}\n📏 文件大小: {size}\n🔑 MD5哈希: \n{md5}"

# ===================== 同名冲突对比弹窗 =====================
class ConflictDialog(tk.Toplevel):
    def __init__(self, parent, src_path, dst_path):
        super().__init__(parent)
        self.title("发现同名文件 - 请对比信息")
        self.geometry("750x500") 
        self.minsize(700, 480)
        self.result = "skip"
        self.grab_set() # 模态窗口，必须处理完才能点主窗口

        main_font = ("Microsoft YaHei UI", 9)
        tk.Label(self, text=f"冲突文件名: {src_path.name}", 
                 font=("Microsoft YaHei UI", 11, "bold"), fg="#d13438", wraplength=650).pack(pady=15)

        # 左右双栏布局
        info_frame = tk.Frame(self)
        info_frame.pack(fill="both", expand=True, padx=20)

        # 左侧：目的地已有文件
        left_box = tk.LabelFrame(info_frame, text="📍 目标目录中已有的 (目的地)", padx=10, pady=10, fg="#666666")
        left_box.pack(side="left", fill="both", expand=True, padx=5)
        tk.Label(left_box, text=get_file_info(dst_path), justify="left", font=main_font).pack(anchor="n")

        # 右侧：源文件（准备移入的）
        right_box = tk.LabelFrame(info_frame, text="📄 准备移入的 (源文件)", padx=10, pady=10, fg="#0078d4")
        right_box.pack(side="right", fill="both", expand=True, padx=5)
        tk.Label(right_box, text=get_file_info(src_path), justify="left", font=main_font).pack(anchor="n")

        # 底部操作按钮
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=25)
        tk.Button(btn_frame, text="跳过 (不处理)", width=15, height=2, command=self.on_skip).pack(side="left", padx=10)
        tk.Button(btn_frame, text="覆盖 (替换旧文件)", width=15, height=2, bg="#d13438", fg="white", command=self.on_replace).pack(side="left", padx=10)
        tk.Button(btn_frame, text="重命名 (保留两者)", width=15, height=2, bg="#107c10", fg="white", command=self.on_rename).pack(side="left", padx=10)

    def on_skip(self): self.result = "skip"; self.destroy()
    def on_replace(self): self.result = "replace"; self.destroy()
    def on_rename(self): self.result = "rename"; self.destroy()

# ===================== 主程序窗口 =====================
class FileOrganizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("智能文件整理工具 (高质清晰版)")
        self.root.geometry("850x650")
        
        self.rules = self.load_config()
        self.folder_path = tk.StringVar()
        
        self.setup_ui()
        # 注册拖拽文件夹功能
        windnd.hook_dropfiles(self.root, func=self.on_drop)

    def load_config(self):
        """载入JSON配置"""
        if CONFIG_FILE.exists():
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return DEFAULT_RULES.copy()
        return DEFAULT_RULES.copy()

    def setup_ui(self):
        """初始化界面布局"""
        self.tabs = ttk.Notebook(self.root)
        self.tab_main = ttk.Frame(self.tabs)
        self.tab_rules = ttk.Frame(self.tabs)
        self.tabs.add(self.tab_main, text=" 📂 文件整理 ")
        self.tabs.add(self.tab_rules, text=" ⚙️ 规则设置 ")
        self.tabs.pack(expand=1, fill="both")

        # --- 整理页布局 ---
        main_font = ("Microsoft YaHei UI", 10)
        tk.Label(self.tab_main, text="💡 提示：可直接拖拽文件夹到窗口内快速选择路径", fg="#666666", font=main_font).pack(pady=10)
        
        path_frame = tk.Frame(self.tab_main)
        path_frame.pack(fill="x", padx=20)
        tk.Entry(path_frame, textvariable=self.folder_path, font=main_font).pack(side="left", fill="x", expand=True, padx=5)
        tk.Button(path_frame, text="浏览文件夹", command=self.select_folder).pack(side="left")

        self.start_btn = tk.Button(self.tab_main, text="🚀 开始整理", font=("Microsoft YaHei UI", 12, "bold"), 
                                   bg="#0078d4", fg="white", height=2, relief="flat", command=self.start_thread)
        self.start_btn.pack(fill="x", padx=40, pady=15)

        self.log_box = scrolledtext.ScrolledText(self.tab_main, height=18, font=("Consolas", 9), bg="#f3f3f3")
        self.log_box.pack(fill="both", expand=True, padx=20, pady=10)

        # --- 规则页布局 ---
        self.setup_rules_ui()

    def setup_rules_ui(self):
        """规则编辑器布局"""
        self.rules_container = tk.Frame(self.tab_rules)
        self.rules_container.pack(fill="both", expand=True, padx=20, pady=10)
        self.render_rules()
        
        btn_bar = tk.Frame(self.tab_rules)
        btn_bar.pack(pady=10)
        tk.Button(btn_bar, text="➕ 新增分类", command=self.add_rule_row).pack(side="left", padx=10)
        tk.Button(btn_bar, text="💾 保存所有规则", bg="#107c10", fg="white", command=self.save_rules_ui).pack(side="left", padx=10)

    def render_rules(self):
        for w in self.rules_container.winfo_children(): w.destroy()
        self.rule_entries = []
        for name, exts in self.rules.items():
            row = tk.Frame(self.rules_container); row.pack(fill="x", pady=2)
            e1 = tk.Entry(row, width=15); e1.insert(0, name); e1.pack(side="left", padx=2)
            e2 = tk.Entry(row); e2.insert(0, exts); e2.pack(side="left", fill="x", expand=True, padx=2)
            tk.Button(row, text="🗑️", command=lambda r=row: r.destroy()).pack(side="right")
            self.rule_entries.append((e1, e2, row))

    def add_rule_row(self):
        row = tk.Frame(self.rules_container); row.pack(fill="x", pady=2)
        e1 = tk.Entry(row, width=15); e1.pack(side="left", padx=2)
        e2 = tk.Entry(row); e2.pack(side="left", fill="x", expand=True, padx=2)
        tk.Button(row, text="🗑️", command=lambda r=row: r.destroy()).pack(side="right")
        self.rule_entries.append((e1, e2, row))

    def save_rules_ui(self):
        new_rules = {}
        for e1, e2, row in self.rule_entries:
            if row.winfo_exists():
                name = e1.get().strip()
                if name: new_rules[name] = e2.get().strip()
        self.rules = new_rules
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.rules, f, ensure_ascii=False, indent=4)
        messagebox.showinfo("成功", "规则已成功保存到本地JSON！")

    def select_folder(self):
        p = filedialog.askdirectory()
        if p: self.folder_path.set(p)

    def on_drop(self, files):
        """拖拽文件夹后的处理逻辑"""
        p = files[0].decode('gbk') # Windows下通常为GBK编码
        if os.path.isdir(p):
            self.folder_path.set(p)
            self.log(f"已通过拖拽载入目录: {p}")

    def log(self, msg):
        self.log_box.insert(tk.END, f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}\n")
        self.log_box.see(tk.END)

    def organize_logic(self):
        """核心整理逻辑"""
        folder = Path(self.folder_path.get())
        if not folder.exists(): return
        
        self.log(">>> 整理任务开始执行...")
        
        # 构建后缀映射表
        ext_map = {}
        for cat, exts in self.rules.items():
            for e in exts.split(','):
                ext_map[e.strip().lower()] = cat

        count = 0
        current_script = Path(sys.argv[0]).name

        for item in folder.iterdir():
            # 过滤：非文件、隐藏文件、脚本自身、日志与配置文件
            if not item.is_file() or item.name.startswith('.') or item.name in [current_script, LOG_FILE.name, CONFIG_FILE.name]:
                continue
            
            # Windows系统隐藏文件检测
            if os.name == 'nt':
                try:
                    import ctypes
                    if ctypes.windll.kernel32.GetFileAttributesW(str(item)) & 2: continue
                except: pass

            suffix = item.suffix.lower()
            category = ext_map.get(suffix, suffix[1:].upper() if suffix else "未知")
            target_dir = folder / category
            target_dir.mkdir(exist_ok=True)
            dst_path = target_dir / item.name

            # --- 冲突对比处理 ---
            action_type = "移动"
            if dst_path.exists():
                dialog = ConflictDialog(self.root, item, dst_path)
                self.root.wait_window(dialog)
                
                if dialog.result == "skip":
                    self.log(f"跳过冲突文件: {item.name}")
                    continue
                elif dialog.result == "replace":
                    os.remove(dst_path)
                    action_type = "覆盖"
                elif dialog.result == "rename": 
                    dst_path = target_dir / f"{item.stem}_{datetime.datetime.now().strftime('%f')}{item.suffix}"
                    action_type = "重命名"

            try:
                shutil.move(str(item), str(dst_path))
                self.log(f"成功({action_type}): {item.name} -> {category}")
                count += 1
            except Exception as e:
                self.log(f"失败: {item.name} (原因: {e})")

        self.log(f">>> 整理完成，共处理文件: {count} 个")
        messagebox.showinfo("任务完成", f"文件整理已结束！\n本次处理文件总数: {count}")

    def start_thread(self):
        if self.folder_path.get():
            threading.Thread(target=self.organize_logic, daemon=True).start()

if __name__ == "__main__":
    # --- 解决Windows高DPI缩放导致的模糊问题 ---
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    
    root = tk.Tk()
    app = FileOrganizerApp(root)
    root.mainloop()