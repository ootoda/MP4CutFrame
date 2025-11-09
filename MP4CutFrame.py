import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import cv2
import os
from pathlib import Path
import threading


class VideoFrameExtractor:
    def __init__(self, root):
        self.root = root
        self.root.title("動画フレーム抽出ツール")
        self.root.geometry("700x600")
        
        # 変数の初期化
        self.video_path = tk.StringVar()
        self.interval = tk.StringVar(value="1.0")
        self.format_var = tk.StringVar(value="jpg")
        self.quality_var = tk.IntVar(value=95)
        self.batch_mode = tk.BooleanVar(value=False)
        
        self.create_widgets()
        
    def create_widgets(self):
        # メインフレーム
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # ドラッグ&ドロップエリア
        drop_frame = ttk.LabelFrame(main_frame, text="動画ファイル", padding="10")
        drop_frame.grid(row=0, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        
        self.drop_label = tk.Label(
            drop_frame,
            text="ここに動画ファイルをドラッグ&ドロップ\nまたは下のボタンでファイル/フォルダを選択",
            bg="#e8f4f8",
            fg="#333",
            font=("Arial", 11),
            height=4,
            relief="solid",
            borderwidth=2
        )
        self.drop_label.pack(fill=tk.BOTH, expand=True)
        
        # ドラッグ&ドロップの設定
        self.drop_label.drop_target_register(DND_FILES)
        self.drop_label.dnd_bind('<<Drop>>', self.on_drop)
        
        # ファイル選択ボタン
        btn_frame = ttk.Frame(drop_frame)
        btn_frame.pack(pady=5)
        
        ttk.Button(btn_frame, text="📁 ファイルを選択", 
                   command=self.select_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="📂 フォルダを選択（一括処理）", 
                   command=self.select_folder).pack(side=tk.LEFT, padx=5)
        
        # 選択されたパス表示
        path_frame = ttk.Frame(main_frame)
        path_frame.grid(row=1, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=5)
        ttk.Label(path_frame, text="選択:").pack(side=tk.LEFT)
        path_entry = ttk.Entry(path_frame, textvariable=self.video_path, state="readonly")
        path_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)
        
        # 設定フレーム
        settings_frame = ttk.LabelFrame(main_frame, text="抽出設定", padding="10")
        settings_frame.grid(row=2, column=0, columnspan=2, sticky=(tk.W, tk.E), pady=10)
        
        # 抽出間隔
        ttk.Label(settings_frame, text="抽出間隔（秒）:").grid(row=0, column=0, sticky=tk.W, pady=5)
        interval_entry = ttk.Entry(settings_frame, textvariable=self.interval, width=15)
        interval_entry.grid(row=0, column=1, sticky=tk.W, padx=5, pady=5)
        ttk.Label(settings_frame, text="※小数点可（例: 0.5, 1.0, 2.5）").grid(
            row=0, column=2, sticky=tk.W, padx=5, pady=5
        )
        
        # 画像フォーマット
        ttk.Label(settings_frame, text="画像フォーマット:").grid(row=1, column=0, sticky=tk.W, pady=5)
        format_frame = ttk.Frame(settings_frame)
        format_frame.grid(row=1, column=1, columnspan=2, sticky=tk.W, padx=5, pady=5)
        ttk.Radiobutton(format_frame, text="JPG", variable=self.format_var, 
                        value="jpg", command=self.on_format_change).pack(side=tk.LEFT, padx=5)
        ttk.Radiobutton(format_frame, text="PNG", variable=self.format_var, 
                        value="png", command=self.on_format_change).pack(side=tk.LEFT, padx=5)
        
        # JPG品質設定
        self.quality_frame = ttk.Frame(settings_frame)
        self.quality_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=5)
        
        ttk.Label(self.quality_frame, text="JPG品質:").pack(side=tk.LEFT, padx=5)
        self.quality_scale = ttk.Scale(
            self.quality_frame,
            from_=10,
            to=100,
            variable=self.quality_var,
            orient=tk.HORIZONTAL,
            length=200,
            command=self.update_quality_label
        )
        self.quality_scale.pack(side=tk.LEFT, padx=5)
        
        self.quality_label = ttk.Label(self.quality_frame, text="95 (高画質)")
        self.quality_label.pack(side=tk.LEFT, padx=5)
        
        # ログ表示エリア
        log_frame = ttk.LabelFrame(main_frame, text="処理ログ", padding="10")
        log_frame.grid(row=3, column=0, columnspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), pady=10)
        
        self.log_text = tk.Text(log_frame, height=12, width=70, state="disabled")
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 実行ボタン
        self.extract_btn = ttk.Button(
            main_frame,
            text="🎬 フレーム抽出開始",
            command=self.start_extraction,
            state="disabled"
        )
        self.extract_btn.grid(row=4, column=0, columnspan=2, pady=10)
        
        # グリッドの重み設定
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)
        
    def on_format_change(self):
        """フォーマット変更時の処理"""
        if self.format_var.get() == "jpg":
            self.quality_scale.config(state="normal")
        else:
            self.quality_scale.config(state="disabled")
            
    def update_quality_label(self, value):
        """品質ラベルの更新"""
        quality = int(float(value))
        if quality >= 90:
            label = f"{quality} (高画質)"
        elif quality >= 70:
            label = f"{quality} (中画質)"
        else:
            label = f"{quality} (低画質)"
        self.quality_label.config(text=label)
        
    def on_drop(self, event):
        """ドラッグ&ドロップ時の処理"""
        import re
        
        # 複数のパス形式に対応
        raw_data = event.data
        self.log_message(f"[デバッグ] 受信データ: {raw_data[:200]}")
        
        # パスのクリーンアップ
        # 1. 波括弧を削除
        path = raw_data.strip()
        if path.startswith('{') and path.endswith('}'):
            path = path[1:-1]
        
        # 2. 前後の空白・改行を削除
        path = path.strip().strip('\n').strip('\r')
        
        # 3. ダブルクォートを削除
        path = path.strip('"').strip("'")
        
        self.log_message(f"[デバッグ] 処理後パス: {path[:200]}")
        self.log_message(f"[デバッグ] パス存在チェック: {os.path.exists(path)}")
        
        # パスの存在確認
        if not os.path.exists(path):
            # エンコーディングの問題を試す
            try:
                # パスを正規化
                path = os.path.normpath(path)
                self.log_message(f"[デバッグ] 正規化後: {path[:200]}")
                self.log_message(f"[デバッグ] 正規化後の存在: {os.path.exists(path)}")
            except:
                pass
        
        # まだ存在しない場合
        if not os.path.exists(path):
            self.log_message(f"エラー: ファイルが見つかりません")
            self.log_message(f"パス: {path}")
            messagebox.showerror(
                "エラー", 
                "ファイルが見つかりません。\n\n"
                "対処法:\n"
                "1. ファイル選択ボタンから選択してください\n"
                "2. ファイル名を短くしてみてください\n"
                "3. 特殊文字（全角括弧など）を含まないフォルダに移動してください"
            )
            return
            
        # ファイルまたはフォルダの処理
        try:
            if os.path.isfile(path):
                # 動画ファイルの拡張子チェック
                ext = os.path.splitext(path)[1].lower()
                if ext in ['.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv', '.webm', '.m4v']:
                    self.video_path.set(path)
                    self.batch_mode.set(False)
                    self.extract_btn.config(state="normal")
                    filename = os.path.basename(path)
                    # 長いファイル名は省略表示
                    if len(filename) > 60:
                        display_name = filename[:57] + "..."
                    else:
                        display_name = filename
                    self.log_message(f"✓ 動画ファイルを選択: {display_name}")
                else:
                    messagebox.showwarning("警告", f"対応していないファイル形式です: {ext}")
            elif os.path.isdir(path):
                self.video_path.set(path)
                self.batch_mode.set(True)
                self.extract_btn.config(state="normal")
                self.log_message(f"✓ フォルダを選択: {os.path.basename(path)}")
            else:
                messagebox.showwarning("警告", "ファイルまたはフォルダとして認識できません")
        except Exception as e:
            self.log_message(f"エラー: {e}")
            messagebox.showerror("エラー", f"ファイル処理中にエラーが発生しました:\n{e}")
            
    def select_file(self):
        """ファイル選択ダイアログ"""
        filename = filedialog.askopenfilename(
            title="動画ファイルを選択",
            filetypes=[
                ("動画ファイル", "*.mp4 *.avi *.mov *.mkv"),
                ("すべてのファイル", "*.*")
            ]
        )
        if filename:
            self.video_path.set(filename)
            self.batch_mode.set(False)
            self.extract_btn.config(state="normal")
            self.log_message(f"動画ファイルを選択: {os.path.basename(filename)}")
            
    def select_folder(self):
        """フォルダ選択ダイアログ"""
        folder = filedialog.askdirectory(title="フォルダを選択（一括処理）")
        if folder:
            self.video_path.set(folder)
            self.batch_mode.set(True)
            self.extract_btn.config(state="normal")
            self.log_message(f"フォルダを選択: {folder}")
            
    def log_message(self, message):
        """ログメッセージの追加"""
        self.log_text.config(state="normal")
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")
        self.root.update()
        
    def extract_frames(self, video_path):
        """動画からフレームを抽出"""
        try:
            interval = float(self.interval.get())
            if interval <= 0:
                raise ValueError("間隔は正の数値を指定してください")
        except ValueError as e:
            self.log_message(f"エラー: {e}")
            return False
            
        # 出力フォルダの作成
        video_name = Path(video_path).stem
        parent_dir = Path(video_path).parent
        
        # まずシンプルなフォルダ名を試す
        import time
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output_dir = parent_dir / f"frames_{timestamp}"
        
        try:
            output_dir.mkdir(exist_ok=True)
            
            # パスの長さをチェック
            test_path = output_dir / "frame_00000_0.00s.jpg"
            path_length = len(str(test_path))
            
            self.log_message(f"元の動画: {video_name[:50]}{'...' if len(video_name) > 50 else ''}")
            self.log_message(f"出力フォルダ: {output_dir}")
            self.log_message(f"パス長: {path_length}文字 (制限: 260文字)")
            
            # パスが長すぎる場合の対策
            if path_length > 250:
                self.log_message(f"エラー: パスが長すぎます")
                self.log_message(f"対策: より短いパスに動画を移動してください")
                self.log_message(f"例: C:\\temp\\ など")
                return False
                
        except Exception as e:
            self.log_message(f"エラー: フォルダ作成失敗 - {e}")
            return False
        
        # 動画を開く
        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            self.log_message(f"エラー: 動画を開けません - {video_path}")
            return False
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        if fps <= 0 or total_frames <= 0:
            self.log_message(f"エラー: 無効な動画ファイル（FPS: {fps}, フレーム数: {total_frames}）")
            cap.release()
            return False
            
        duration = total_frames / fps
        
        self.log_message(f"動画情報: {fps:.2f} FPS, 総フレーム数: {total_frames}, 長さ: {duration:.2f}秒")
        self.log_message(f"抽出間隔: {interval}秒ごと")
        
        frame_interval = int(fps * interval)
        if frame_interval <= 0:
            frame_interval = 1
            
        self.log_message(f"フレーム間隔: {frame_interval}フレームごと")
        
        frame_count = 0
        extracted_count = 0
        
        format_ext = self.format_var.get()
        
        # JPGの場合の圧縮設定
        if format_ext == "jpg":
            encode_params = [cv2.IMWRITE_JPEG_QUALITY, self.quality_var.get()]
        else:
            encode_params = [cv2.IMWRITE_PNG_COMPRESSION, 3]
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            if frame_count % frame_interval == 0:
                timestamp = frame_count / fps
                output_filename = f"frame_{extracted_count:05d}_{timestamp:.2f}s.{format_ext}"
                output_path = output_dir / output_filename
                
                # デバッグ情報（最初のフレームのみ）
                if extracted_count == 0:
                    self.log_message(f"フレーム情報:")
                    self.log_message(f"  形状: {frame.shape}")
                    self.log_message(f"  データ型: {frame.dtype}")
                    self.log_message(f"  出力パス: {output_path}")
                    self.log_message(f"  フォルダ存在: {output_dir.exists()}")
                    self.log_message(f"  書き込み可能: {os.access(output_dir, os.W_OK)}")
                
                # 画像の書き込み（OpenCVがパスを処理できない場合の対策）
                try:
                    # 方法1: 通常の書き込みを試す
                    success = cv2.imwrite(str(output_path), frame, encode_params)
                    
                    # 方法1が失敗した場合、方法2を試す（バイナリ書き込み）
                    if not success or not os.path.exists(output_path):
                        # NumPyのエンコード機能を使用
                        is_success, buffer = cv2.imencode(f'.{format_ext}', frame, encode_params)
                        if is_success:
                            with open(output_path, 'wb') as f:
                                f.write(buffer)
                            success = True
                        else:
                            success = False
                    
                    if success and os.path.exists(output_path):
                        extracted_count += 1
                        if extracted_count <= 3 or extracted_count % 10 == 0:
                            self.log_message(f"  保存成功: {output_filename}")
                    else:
                        self.log_message(f"  エラー: 保存失敗 - {output_filename}")
                        if extracted_count == 0:
                            self.log_message(f"  ※パスに特殊文字が含まれている可能性があります")
                        
                except Exception as e:
                    self.log_message(f"  例外発生: {e} - {output_filename}")
                
            frame_count += 1
            
        cap.release()
        
        if extracted_count > 0:
            self.log_message(f"✓ 完了: {extracted_count}枚のフレームを抽出")
            self.log_message(f"  保存先: {output_dir}")
            
            # フォルダを開く
            try:
                import subprocess
                import platform
                if platform.system() == "Windows":
                    os.startfile(output_dir)
                elif platform.system() == "Darwin":  # macOS
                    subprocess.Popen(["open", output_dir])
                else:  # Linux
                    subprocess.Popen(["xdg-open", output_dir])
            except:
                pass
        else:
            self.log_message(f"警告: フレームが抽出されませんでした")
            
        self.log_message("")
        return True
        
    def start_extraction(self):
        """抽出処理の開始"""
        def extraction_thread():
            self.extract_btn.config(state="disabled")
            
            if self.batch_mode.get():
                # 一括処理
                folder = self.video_path.get()
                video_files = []
                for ext in ['.mp4', '.avi', '.mov', '.mkv']:
                    video_files.extend(Path(folder).glob(f'*{ext}'))
                    video_files.extend(Path(folder).glob(f'*{ext.upper()}'))
                
                if not video_files:
                    self.log_message("エラー: フォルダ内に動画ファイルが見つかりません")
                    self.extract_btn.config(state="normal")
                    return
                    
                self.log_message(f"=== 一括処理開始: {len(video_files)}個の動画 ===\n")
                
                for i, video_file in enumerate(video_files, 1):
                    self.log_message(f"[{i}/{len(video_files)}] 処理中: {video_file.name}")
                    self.extract_frames(str(video_file))
                    
                self.log_message("=== すべての処理が完了しました ===")
                messagebox.showinfo("完了", f"{len(video_files)}個の動画の処理が完了しました")
            else:
                # 単一ファイル処理
                video_path = self.video_path.get()
                self.log_message(f"=== 処理開始: {os.path.basename(video_path)} ===\n")
                success = self.extract_frames(video_path)
                if success:
                    messagebox.showinfo("完了", "フレームの抽出が完了しました")
                    
            self.extract_btn.config(state="normal")
            
        # 別スレッドで実行
        thread = threading.Thread(target=extraction_thread, daemon=True)
        thread.start()


if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = VideoFrameExtractor(root)
    root.mainloop()