import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, ttk
import threading
import pyautogui
import time
import os
import sys
import pyperclip
import pygetwindow as gw
from PIL import Image, ImageTk

# 設定 PyAutoGUI 的安全設定
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

class OverlayWindow:
    def __init__(self, master):
        self.top = tk.Toplevel(master)
        self.top.overrideredirect(True) # 無邊框
        self.top.attributes("-topmost", True) # 最上層
        self.top.attributes("-alpha", 0.85) # 透明度
        self.top.config(bg="black")

        # 取得螢幕寬度並置中
        screen_width = self.top.winfo_screenwidth()
        width = 600
        height = 60
        x = (screen_width - width) // 2
        y = 30 # 距離頂部 30px
        self.top.geometry(f"{width}x{height}+{x}+{y}")
        
        # 顯示內容
        self.lbl_status = tk.Label(self.top, text="準備開始...", fg="#FFD700", bg="black", font=("Microsoft JhengHei", 14, "bold"))
        self.lbl_status.pack(pady=(10, 5))
        
        self.progress = ttk.Progressbar(self.top, orient="horizontal", length=550, mode="determinate")
        self.progress.pack(pady=5)
        
    def update_status(self, text, percent):
        self.lbl_status.config(text=text)
        self.progress["value"] = percent
        self.top.update()

    def close(self):
        self.top.destroy()

class XQImporterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("XQ 全球贏家 - 腳本自動匯入小幫手")
        self.root.geometry("600x600")
        self.overlay = None 

        # 設定應用程式圖示
        icon_path = os.path.join(os.path.dirname(__file__), "app_icon.png")
        if os.path.exists(icon_path):
            try:
                img = Image.open(icon_path)
                photo = ImageTk.PhotoImage(img)
                self.root.iconphoto(False, photo)
            except Exception as e:
                print(f"無法載入圖示: {e}")

        # --- UI 元件 ---
        
        # 選單列
        menubar = tk.Menu(root)
        tools_menu = tk.Menu(menubar, tearoff=0)
        tools_menu.add_command(label="圖示校正精靈 (擷取按鈕圖)", command=self.open_capture_wizard)
        menubar.add_cascade(label="工具", menu=tools_menu)
        root.config(menu=menubar)

        # 1. 視窗選擇區
        frame_window = tk.LabelFrame(root, text="步驟 1: 選擇目標視窗", padx=5, pady=5)
        frame_window.pack(fill=tk.X, padx=10, pady=5)
        
        tk.Label(frame_window, text="請選擇 XQ 主視窗:").pack(side=tk.LEFT)
        
        self.combo_windows = ttk.Combobox(frame_window, state="readonly", width=40)
        self.combo_windows.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        
        btn_refresh = tk.Button(frame_window, text="重新整理", command=self.refresh_windows)
        btn_refresh.pack(side=tk.LEFT)
        
        # 2. 檔案選取區
        frame_file = tk.LabelFrame(root, text="步驟 2: 選擇腳本檔案", padx=5, pady=5)
        frame_file.pack(fill=tk.X, padx=10, pady=5)
        
        self.entry_path = tk.Entry(frame_file, width=40)
        self.entry_path.pack(side=tk.LEFT, padx=5, expand=True, fill=tk.X)
        
        btn_browse = tk.Button(frame_file, text="瀏覽...", command=self.browse_file)
        btn_browse.pack(side=tk.LEFT)
        
        # 3. 控制區
        frame_ctrl = tk.Frame(root, pady=10)
        frame_ctrl.pack(fill=tk.X)
        
        self.btn_run = tk.Button(frame_ctrl, text="開始自動匯入", command=self.start_thread, 
                                 bg="#FFD700", fg="black", font=("Arial", 12, "bold"), height=2)
        self.btn_run.pack(fill=tk.X, padx=20)
        
        # 4. Log 顯示區
        self.txt_log = scrolledtext.ScrolledText(root, state='disabled', height=10)
        self.txt_log.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 初始化
        self.refresh_windows()
        self.log("程式已啟動。請選擇 XQ 主視窗與 .XSB 檔案。")

    def log(self, msg, progress_text=None, progress_percent=None):
        """將訊息寫入 Log 區域，並更新懸浮視窗"""
        def _write():
            self.txt_log.config(state='normal')
            self.txt_log.insert(tk.END, msg + "\n")
            self.txt_log.see(tk.END)
            self.txt_log.config(state='disabled')
            
            # 更新懸浮視窗
            if self.overlay and progress_text:
                self.overlay.update_status(progress_text, progress_percent)

        self.root.after(0, _write)

    def refresh_windows(self):
        try:
            candidates = gw.getWindowsWithTitle("XQ全球贏家")
            visible_windows = [w for w in candidates if w.visible]
            
            if not visible_windows:
                values = ["(找不到 XQ 視窗，請先開啟軟體)"]
                self.combo_windows['values'] = values
                self.combo_windows.current(0)
            else:
                window_titles = [f"{w.title} (ID: {w._hWnd})" for w in visible_windows]
                self.combo_windows['values'] = window_titles
                self.combo_windows.current(0)
                self.log(f"已更新視窗列表，找到 {len(visible_windows)} 個視窗。")
        except Exception as e:
            self.log(f"掃描視窗失敗: {e}")

    def browse_file(self):
        filename = filedialog.askopenfilename(filetypes=[("XQ Script", "*.xsb"), ("All Files", "*.*")])
        if filename:
            self.entry_path.delete(0, tk.END)
            self.entry_path.insert(0, filename)

    def start_thread(self):
        path = self.entry_path.get().strip()
        window_selection = self.combo_windows.get()
        
        if not path:
            messagebox.showwarning("警告", "請先選擇檔案！")
            return
        
        if "找不到 XQ 視窗" in window_selection:
            messagebox.showwarning("警告", "請先確認 XQ 軟體已開啟，並點擊「重新整理」找到視窗。")
            return

        if not os.path.exists(path):
            messagebox.showerror("錯誤", "檔案不存在！")
            return

        # 檢查是否已有按鈕圖示，如果沒有則提示校正
        current_dir = os.path.dirname(os.path.abspath(__file__))
        btn_select = os.path.join(current_dir, "btn_select_all.png")
        btn_confirm = os.path.join(current_dir, "btn_confirm.png")
        
        if not (os.path.exists(btn_select) and os.path.exists(btn_confirm)):
            ask_calib = messagebox.askyesno(
                "初次設定", 
                "這是您第一次執行，程式還認不得「全選」與「確認」按鈕。\n\n"
                "是否現在執行「圖示校正精靈」來截取這些按鈕？\n"
                "(強烈建議選擇 是，否則自動化可能會失敗)"
            )
            if ask_calib:
                self.open_capture_wizard()
                return # 校正完讓用戶重新點開始

        self.btn_run.config(state=tk.DISABLED, text="執行中...")
        
        try:
            target_hwnd = int(window_selection.split("ID: ")[1].strip(")"))
        except:
            target_hwnd = None
            
        t = threading.Thread(target=self.run_automation, args=(path, target_hwnd))
        t.daemon = True
        t.start()

    def focus_specific_window(self, hwnd):
        try:
            windows = gw.getAllWindows()
            target = None
            for w in windows:
                if w._hWnd == hwnd:
                    target = w
                    break
            
            if target:
                self.log(f"正在聚焦視窗: {target.title}")
                if target.isMinimized:
                    target.restore()
                target.activate()
                time.sleep(1)
                return True
            else:
                self.log(f"❌ 找不到 ID 為 {hwnd} 的視窗")
                return False
        except Exception as e:
            self.log(f"❌ 無法聚焦視窗: {e}")
            return False

    def click_image(self, image_path, confidence=0.8, retries=5):
        filename = os.path.basename(image_path)
        self.log(f"正在尋找圖示: {filename} (嘗試 {retries} 次)")
        
        if not os.path.exists(image_path):
            self.log(f"❌ 錯誤: 找不到圖示檔案: {image_path}")
            return False

        use_confidence = True
        attempt = 0
        while attempt < retries:
            try:
                if use_confidence:
                    try:
                        location = pyautogui.locateCenterOnScreen(image_path, confidence=confidence)
                    except TypeError:
                        self.log("⚠️ 警告: 未安裝 OpenCV，降級為精確比對。")
                        use_confidence = False
                        continue
                    except Exception as e:
                        if "cv2" in str(e) or "opencv" in str(e).lower():
                             self.log("⚠️ 警告: OpenCV 錯誤，降級為精確比對。")
                             use_confidence = False
                             continue
                        raise e
                else:
                    location = pyautogui.locateCenterOnScreen(image_path)

                if location:
                    self.log(f"✅ 找到圖示於: {location}")
                    pyautogui.click(location)
                    return True
            except pyautogui.ImageNotFoundException:
                pass 
            except Exception as e:
                self.log(f"❌ 圖像辨識錯誤: {e}")
                break
            
            self.log(f"找不到圖示... {attempt+1}/{retries}")
            time.sleep(1)
            attempt += 1
        
        self.log("❌ 錯誤: 無法在螢幕上找到指定的圖示。")
        return False

    def open_capture_wizard(self):
        msg = (
            "這是一個「圖示截取精靈」，用來教程式識別按鈕。\n\n"
            "待會會有兩步驟：\n"
            "1. 截取「全選」按鈕\n"
            "2. 截取「確認」按鈕\n\n"
            "按下「確定」後，請將滑鼠游標移動到目標按鈕的**正中心**。\n"
            "倒數 3 秒後程式會自動截取游標周圍的小圖。"
        )
        if not messagebox.askokcancel("圖示截取精靈", msg):
            return

        self.capture_button("全選", "btn_select_all.png")
        self.capture_button("確認", "btn_confirm.png")
        
        self.log("✅ 圖示截取完成！請重新嘗試執行匯入。")
        messagebox.showinfo("完成", "圖示已更新，請重新執行匯入。")

    def capture_button(self, btn_name, filename):
        try:
            top = tk.Toplevel(self.root)
            top.title(f"截取：{btn_name}")
            top.geometry("300x100")
            top.attributes("-topmost", True)
            
            lbl = tk.Label(top, text="請將滑鼠移到按鈕上...", font=("Arial", 14), pady=20)
            lbl.pack()
            top.update()
            
            for i in range(3, 0, -1):
                lbl.config(text=f"請移動滑鼠到「{btn_name}」按鈕\n剩餘 {i} 秒...")
                top.update()
                time.sleep(1)
            
            x, y = pyautogui.position()
            region_size = 30
            full_screenshot = pyautogui.screenshot()
            
            left = max(0, x - region_size)
            top_y = max(0, y - region_size // 2)
            
            crop_img = full_screenshot.crop((left, top_y, left + region_size * 2, top_y + region_size))
            
            save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
            crop_img.save(save_path)
            
            lbl.config(text="截取成功！")
            top.update()
            time.sleep(0.5)
            top.destroy()
            
            self.log(f"已儲存 {btn_name} 圖示: {filename}")
            
        except Exception as e:
            self.log(f"截圖失敗: {e}")
            messagebox.showerror("錯誤", f"截圖失敗: {e}")

    def run_automation(self, filepath, target_hwnd):
        try:
            self.root.after(0, lambda: setattr(self, 'overlay', OverlayWindow(self.root)))
            time.sleep(0.5)
            
            filepath = os.path.abspath(filepath)
            self.log(f"🚀 開始匯入檔案: {filepath}", "正在初始化...", 5)

            # 1. 聚焦使用者指定的視窗
            self.log("正在聚焦 XQ 主視窗...", "正在聚焦主視窗...", 10)
            if not self.focus_specific_window(target_hwnd):
                self.log("⚠️ 視窗聚焦失敗，中止操作。")
                self.reset_ui()
                return

            # 2. 進入編輯器
            self.log("正在開啟 XScript 編輯器 (Alt+D -> E)...", "開啟編輯器中...", 30)
            pyautogui.hotkey('alt', 'd')
            time.sleep(1)
            pyautogui.press('e')
            self.log("等待編輯器啟動 (3秒)...")
            time.sleep(3)

            # 3. 尋找匯入按鈕
            self.log("正在尋找匯入按鈕...", "尋找匯入按鈕...", 50)
            self.find_and_focus_window("XScript")
            current_dir = os.path.dirname(os.path.abspath(__file__))
            icon_path = os.path.join(current_dir, "import_icon_source.png")

            if not self.click_image(icon_path, confidence=0.8, retries=3):
                self.log("⚠️ 自動點擊「匯入」圖示失敗。")
                self.log("請嘗試手動點擊「匯入」按鈕 (或是使用選單 工具->圖示校正 重新截圖)")
                self.log("我將在 3 秒後繼續嘗試貼上路徑...")
                time.sleep(3)
            
            time.sleep(1)

            # 4. 輸入路徑
            self.log("正在輸入檔案路徑...", "輸入檔案路徑...", 70)
            pyperclip.copy(filepath)
            time.sleep(0.5)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(1)
            pyautogui.press('enter')
            time.sleep(2)

            # 5. 確認匯入
            self.log("正在處理確認視窗...", "點擊確認中...", 90)
            
            btn_select_all_path = os.path.join(current_dir, "btn_select_all.png")
            btn_confirm_path = os.path.join(current_dir, "btn_confirm.png")
            
            clicked_confirm = False
            
            if os.path.exists(btn_select_all_path):
                self.log("嘗試尋找「全選」圖示...")
                if self.click_image(btn_select_all_path, confidence=0.9, retries=2):
                    time.sleep(0.5)
                else:
                    self.log("找不到全選圖示，嘗試鍵盤 Alt+A...")
                    pyautogui.hotkey('alt', 'a')
            else:
                self.log("無全選圖示，嘗試鍵盤 Alt+A...")
                pyautogui.hotkey('alt', 'a')

            time.sleep(1)
            
            if os.path.exists(btn_confirm_path):
                self.log("嘗試尋找「確認」圖示...")
                if self.click_image(btn_confirm_path, confidence=0.9, retries=3):
                    clicked_confirm = True
            
            if not clicked_confirm:
                self.log("找不到確認圖示，嘗試鍵盤 Enter...")
                pyautogui.press('enter')
            
            self.log("🎉 流程執行完畢！請檢查是否匯入成功。", "完成！", 100)
            time.sleep(1)
            messagebox.showinfo("完成", "自動化腳本執行完畢")

        except Exception as e:
            self.log(f"❌ 發生未預期的錯誤: {e}")
            messagebox.showerror("錯誤", f"發生錯誤:\n{e}")
        finally:
            self.reset_ui()

    def reset_ui(self):
        def _reset():
            if self.overlay:
                self.overlay.close()
                self.overlay = None
            self.btn_run.config(state=tk.NORMAL, text="開始自動匯入")
        self.root.after(0, _reset)

    def find_and_focus_window(self, title_keyword):
        # 這是為了兼容之前的 code，可以選擇保留或整合
        pass 

if __name__ == "__main__":
    if float(sys.version[:3]) >= 3.10: 
        try:
            from ctypes import windll
            windll.shcore.SetProcessDpiAwareness(1)
        except:
            pass

    root = tk.Tk()
    app = XQImporterApp(root)
    root.mainloop()
