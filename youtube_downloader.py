import tkinter as tk
from tkinter import ttk, messagebox, filedialog, scrolledtext
import threading
import os
import subprocess
import sys
import re
from pathlib import Path
import datetime
import json

class YouTubeDownloader:
    def __init__(self, root):
        self.root = root
        self.root.title("YouTube Downloader Pro")
        self.root.geometry("800x700")
        self.root.resizable(False, False)
        
        # Check and update yt-dlp
        self.ensure_yt_dlp_updated()
        
        # Variable to store download path
        self.download_path = str(Path.home() / "Downloads")
        
        # Flag to track if download is in progress
        self.downloading = False
        
        self.setup_ui()
        self.run_diagnostics()
    
    def ensure_yt_dlp_updated(self):
        """Check yt-dlp version and update if needed"""
        try:
            result = subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True)
            if result.returncode == 0:
                version = result.stdout.strip()
                print(f"Current yt-dlp version: {version}")
                
                # Check if version is from 2025 (assuming newer versions exist)
                if "2025" in version:
                    response = messagebox.askyesno(
                        "Update Available",
                        f"Your yt-dlp version ({version}) might be outdated.\n"
                        "YouTube frequently changes their systems, so updating is recommended.\n\n"
                        "Would you like to update to the latest version now?"
                    )
                    if response:
                        self.update_yt_dlp()
        except Exception as e:
            print(f"Error checking yt-dlp: {e}")
    
    def update_yt_dlp(self):
        """Update yt-dlp to latest version"""
        try:
            self.log("🔄 Updating yt-dlp...", "INFO")
            
            # Try self-update first
            result = subprocess.run(["yt-dlp", "-U"], capture_output=True, text=True)
            
            if result.returncode == 0:
                self.log("✅ yt-dlp updated successfully!", "SUCCESS")
            else:
                # Fall back to pip update
                self.log("⚠️ Self-update failed, trying pip...", "WARNING")
                pip_result = subprocess.run(
                    [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"],
                    capture_output=True, text=True
                )
                if pip_result.returncode == 0:
                    self.log("✅ yt-dlp updated successfully via pip!", "SUCCESS")
                else:
                    self.log("❌ Failed to update yt-dlp", "ERROR")
        except Exception as e:
            self.log(f"❌ Error updating yt-dlp: {str(e)}", "ERROR")
    
    def run_diagnostics(self):
        """Run diagnostic checks and display results"""
        self.log("🔍 Running system diagnostics...", "INFO")
        
        # Check yt-dlp
        try:
            result = subprocess.run(["yt-dlp", "--version"], capture_output=True, text=True)
            if result.returncode == 0:
                self.log(f"✅ yt-dlp version: {result.stdout.strip()}", "SUCCESS")
            else:
                self.log("❌ yt-dlp not working properly", "ERROR")
        except Exception as e:
            self.log(f"❌ yt-dlp error: {str(e)}", "ERROR")
        
        # Check ffmpeg
        try:
            result = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
            if result.returncode == 0:
                version_line = result.stdout.split('\n')[0]
                self.log(f"✅ ffmpeg: {version_line}", "SUCCESS")
            else:
                self.log("❌ ffmpeg not found (required for MP3 conversion)", "WARNING")
        except Exception as e:
            self.log("❌ ffmpeg not installed or not in PATH", "WARNING")
        
        # Check internet connection
        try:
            subprocess.run(["ping", "-n", "1", "8.8.8.8"], capture_output=True, timeout=5)
            self.log("✅ Internet connection: OK", "SUCCESS")
        except:
            self.log("⚠️ Internet connection: Unable to verify", "WARNING")
        
        self.log("🔧 Diagnostics complete.", "INFO")
    
    def setup_ui(self):
        # Title Frame
        title_frame = tk.Frame(self.root, bg="#f0f0f0", height=80)
        title_frame.pack(fill="x")
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(
            title_frame,
            text="🎬 YouTube Downloader Pro",
            font=("Arial", 20, "bold"),
            fg="#333333",
            bg="#f0f0f0"
        )
        title_label.pack(pady=20)
        
        # Main Content Frame
        main_frame = tk.Frame(self.root, padx=20, pady=10)
        main_frame.pack(fill="both", expand=True)
        
        # URL Input Frame
        url_frame = tk.LabelFrame(main_frame, text="Video URL", font=("Arial", 11, "bold"), padx=10, pady=10)
        url_frame.pack(fill="x", pady=(0, 10))
        
        self.url_entry = tk.Entry(url_frame, font=("Arial", 11), width=50)
        self.url_entry.pack(fill="x", pady=(5, 0))
        
        # Button Frame
        button_frame = tk.Frame(url_frame)
        button_frame.pack(fill="x", pady=(5, 0))
        
        paste_btn = tk.Button(
            button_frame,
            text="📋 Paste",
            command=self.paste_url,
            bg="#607D8B",
            fg="white",
            font=("Arial", 9),
            width=8
        )
        paste_btn.pack(side="left", padx=(0, 5))
        
        test_btn = tk.Button(
            button_frame,
            text="🔍 Test URL",
            command=self.test_url,
            bg="#FF9800",
            fg="white",
            font=("Arial", 9),
            width=8
        )
        test_btn.pack(side="left")
        
        # Format Selection Frame
        format_frame = tk.LabelFrame(main_frame, text="Format Settings", font=("Arial", 11, "bold"), padx=10, pady=10)
        format_frame.pack(fill="x", pady=(0, 10))
        
        self.format_var = tk.StringVar(value="mp4")
        
        mp4_radio = tk.Radiobutton(
            format_frame,
            text="MP4 Video (Best Quality)",
            variable=self.format_var,
            value="mp4",
            font=("Arial", 10)
        )
        mp4_radio.pack(anchor="w")
        
        mp3_radio = tk.Radiobutton(
            format_frame,
            text="MP3 Audio",
            variable=self.format_var,
            value="mp3",
            font=("Arial", 10)
        )
        mp3_radio.pack(anchor="w")
        
        # Quality selection
        self.quality_var = tk.StringVar(value="192")
        quality_frame = tk.Frame(format_frame)
        quality_frame.pack(anchor="w", padx=(20, 0), pady=(5, 0))
        
        tk.Label(quality_frame, text="Audio Quality:", font=("Arial", 9)).pack(side="left")
        
        qualities = [("128k", "128"), ("192k", "192"), ("320k", "320")]
        for text, value in qualities:
            tk.Radiobutton(
                quality_frame,
                text=text,
                variable=self.quality_var,
                value=value,
                font=("Arial", 9)
            ).pack(side="left", padx=(5, 0))
        
        # Download Location Frame
        location_frame = tk.LabelFrame(main_frame, text="Save Location", font=("Arial", 11, "bold"), padx=10, pady=10)
        location_frame.pack(fill="x", pady=(0, 10))
        
        location_entry_frame = tk.Frame(location_frame)
        location_entry_frame.pack(fill="x")
        
        self.location_var = tk.StringVar(value=self.download_path)
        location_entry = tk.Entry(
            location_entry_frame,
            textvariable=self.location_var,
            font=("Arial", 10),
            state="readonly",
            bg="white"
        )
        location_entry.pack(side="left", fill="x", expand=True)
        
        browse_btn = tk.Button(
            location_entry_frame,
            text="Browse",
            command=self.browse_folder,
            bg="#4CAF50",
            fg="white",
            font=("Arial", 10),
            width=8
        )
        browse_btn.pack(side="right", padx=(5, 0))
        
        # Download Button
        self.download_btn = tk.Button(
            main_frame,
            text="⬇️ Download",
            command=self.start_download,
            bg="#2196F3",
            fg="white",
            font=("Arial", 12, "bold"),
            height=2
        )
        self.download_btn.pack(fill="x", pady=(0, 10))
        
        # Progress Bar
        progress_frame = tk.Frame(main_frame)
        progress_frame.pack(fill="x", pady=(0, 10))
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            variable=self.progress_var,
            maximum=100,
            length=400,
            mode='determinate'
        )
        self.progress_bar.pack(side="left", fill="x", expand=True)
        
        self.percent_label = tk.Label(
            progress_frame,
            text="0%",
            font=("Arial", 10, "bold"),
            width=5
        )
        self.percent_label.pack(side="right", padx=(5, 0))
        
        # Status Label
        self.status_label = tk.Label(
            main_frame,
            text="Ready",
            font=("Arial", 10),
            fg="#666666",
            anchor="w"
        )
        self.status_label.pack(fill="x", pady=(0, 10))
        
        # Log Window
        log_frame = tk.LabelFrame(main_frame, text="Download Log", font=("Arial", 11, "bold"), padx=10, pady=10)
        log_frame.pack(fill="both", expand=True)
        
        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            height=15,
            font=("Consolas", 9),
            wrap="word",
            state="disabled",
            bg="#1e1e1e",
            fg="#d4d4d4"
        )
        self.log_text.pack(fill="both", expand=True)
        
        # Control Buttons
        control_frame = tk.Frame(log_frame)
        control_frame.pack(fill="x", pady=(5, 0))
        
        clear_log_btn = tk.Button(
            control_frame,
            text="Clear Log",
            command=self.clear_log,
            bg="#607D8B",
            fg="white",
            font=("Arial", 9),
            width=10
        )
        clear_log_btn.pack(side="left", padx=(0, 5))
        
        update_btn = tk.Button(
            control_frame,
            text="🔄 Update yt-dlp",
            command=self.update_yt_dlp,
            bg="#9C27B0",
            fg="white",
            font=("Arial", 9),
            width=12
        )
        update_btn.pack(side="left")
        
        self.log("Application started. Use 'Test URL' to check if the video is accessible.", "INFO")
    
    def paste_url(self):
        """Paste URL from clipboard"""
        try:
            clipboard_text = self.root.clipboard_get()
            self.url_entry.delete(0, tk.END)
            self.url_entry.insert(0, clipboard_text)
            self.log("📋 URL pasted from clipboard", "INFO")
        except:
            messagebox.showinfo("Clipboard", "No URL found in clipboard")
    
    def test_url(self):
        """Test if the URL is accessible and get video info"""
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showerror("Error", "Please enter a URL")
            return
        
        self.log(f"🔍 Testing URL: {url}", "INFO")
        self.status_label.config(text="Testing URL...")
        
        thread = threading.Thread(target=self._test_url_thread, args=(url,))
        thread.daemon = True
        thread.start()
    
    def _test_url_thread(self, url):
        """Thread function to test URL"""
        try:
            # Try with different client types to work around YouTube changes
            cmd = [
                "yt-dlp",
                "--dump-json",
                "--no-playlist",
                "--extractor-args", "youtube:player_client=default",
                url
            ]
            
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if process.returncode == 0:
                data = json.loads(process.stdout)
                
                self.root.after(0, self.log, f"✅ URL is valid!", "SUCCESS")
                self.root.after(0, self.log, f"   Title: {data.get('title', 'Unknown')}", "INFO")
                self.root.after(0, self.log, f"   Duration: {data.get('duration', 'Unknown')} seconds", "INFO")
                self.root.after(0, self.log, f"   Uploader: {data.get('uploader', 'Unknown')}", "INFO")
                
                self.root.after(0, self.status_label.config, 
                              text=f"Valid video: {data.get('title', 'Unknown')[:50]}...")
            else:
                error_msg = process.stderr if process.stderr else "Unknown error"
                self.root.after(0, self.log, f"❌ URL test failed: {error_msg}", "ERROR")
                self.root.after(0, self.status_label.config, text="URL test failed")
                
        except Exception as e:
            self.root.after(0, self.log, f"❌ Error testing URL: {str(e)}", "ERROR")
    
    def log(self, message, level="INFO"):
        """Add message to log window"""
        self.log_text.config(state="normal")
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        
        # Color coding
        if level == "ERROR" or "❌" in message:
            color = "#f44336"
        elif level == "SUCCESS" or "✅" in message:
            color = "#4CAF50"
        elif level == "WARNING" or "⚠️" in message:
            color = "#ff9800"
        else:
            color = "#d4d4d4"
        
        self.log_text.insert(tk.END, f"[{timestamp}] ", "timestamp")
        self.log_text.insert(tk.END, f"{message}\n", color)
        
        self.log_text.tag_config("timestamp", foreground="#888888")
        self.log_text.tag_config(color, foreground=color)
        
        self.log_text.see(tk.END)
        self.log_text.config(state="disabled")
        self.root.update_idletasks()
    
    def browse_folder(self):
        """Open folder browser dialog"""
        folder = filedialog.askdirectory(initialdir=self.download_path)
        if folder:
            self.download_path = folder
            self.location_var.set(folder)
            self.log(f"📁 Download location changed to: {folder}", "INFO")
    
    def clear_log(self):
        """Clear the log window"""
        self.log_text.config(state="normal")
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state="disabled")
        self.log("Log cleared", "INFO")
    
    def update_progress(self, value):
        """Update progress bar and percentage"""
        self.progress_var.set(value)
        self.percent_label.config(text=f"{int(value)}%")
    
    def update_status(self, message):
        """Update status label"""
        self.status_label.config(text=message)
    
    def start_download(self):
        """Start download in a separate thread"""
        url = self.url_entry.get().strip()
        
        if not url:
            messagebox.showerror("Error", "Please enter a YouTube URL")
            return
        
        # Disable download button
        self.download_btn.config(state="disabled", bg="#cccccc")
        self.update_status("Starting download...")
        self.progress_var.set(0)
        self.percent_label.config(text="0%")
        
        self.log(f"🎬 Starting download attempt from: {url}", "INFO")
        
        thread = threading.Thread(target=self.download_video, args=(url,))
        thread.daemon = True
        thread.start()
    
    def download_video(self, url):
        """Download video with YouTube workarounds"""
        try:
            format_type = self.format_var.get()
            quality = self.quality_var.get()
            
            # Base command with YouTube-specific fixes
            base_cmd = [
                "yt-dlp",
                "--no-playlist",
                "--extractor-args", "youtube:player_client=default",  # Fix for SABR issue
                "--concurrent-fragments", "1",  # Reduce concurrent downloads to avoid rate limiting
                "--retries", "10",  # Increase retry count
                "--fragment-retries", "10",  # Retry fragments
                "-o", f"{self.download_path}/%(title)s.%(ext)s",
                "--verbose",
                url
            ]
            
            # Add format-specific options
            if format_type == "mp3":
                self.log("🎵 Preparing MP3 download...", "INFO")
                cmd = [
                    "yt-dlp",
                    "-x",
                    "--audio-format", "mp3",
                    "--audio-quality", quality,
                    "--embed-thumbnail",
                    "--add-metadata",
                    "--no-playlist",
                    "--extractor-args", "youtube:player_client=default",
                    "--concurrent-fragments", "1",
                    "--retries", "10",
                    "--fragment-retries", "10",
                    "-o", f"{self.download_path}/%(title)s.%(ext)s",
                    "--verbose",
                    url
                ]
            else:
                self.log("🎬 Preparing MP4 download...", "INFO")
                # Try different format selections to work around YouTube issues
                cmd = [
                    "yt-dlp",
                    "-f", "best[height<=1080][ext=mp4]/best[ext=mp4]/best",  # More flexible format selection
                    "--no-playlist",
                    "--extractor-args", "youtube:player_client=default",
                    "--concurrent-fragments", "1",
                    "--retries", "10",
                    "--fragment-retries", "10",
                    "-o", f"{self.download_path}/%(title)s.%(ext)s",
                    "--verbose",
                    url
                ]
            
            self.log(f"Running command: {' '.join(cmd)}", "DEBUG")
            
            # Run the download
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Monitor output
            for line in process.stdout:
                if line.strip():
                    self.root.after(0, self.log, line.strip(), "DEBUG" if line.startswith('[debug]') else "INFO")
                    
                    # Check for errors
                    if "ERROR:" in line:
                        self.root.after(0, self.log, f"❌ {line.strip()}", "ERROR")
                    
                    # Extract progress
                    if "%" in line and "[download]" in line:
                        match = re.search(r'(\d+(?:\.\d+)?)%', line)
                        if match:
                            percentage = float(match.group(1))
                            self.root.after(0, self.update_progress, percentage)
                            
                            if "at" in line and "ETA" in line:
                                parts = line.split()
                                for i, part in enumerate(parts):
                                    if part == "at" and i+1 < len(parts):
                                        speed = parts[i+1]
                                    if part == "ETA" and i+1 < len(parts):
                                        eta = parts[i+1]
                                        self.root.after(0, self.update_status, 
                                                      f"Downloading... {speed} - ETA: {eta}")
            
            process.wait()
            
            if process.returncode == 0:
                self.root.after(0, self.download_success)
            else:
                self.root.after(0, self.download_failed, f"Download failed with code {process.returncode}")
                
        except Exception as e:
            self.root.after(0, self.log, f"❌ Unexpected error: {str(e)}", "ERROR")
            import traceback
            self.root.after(0, self.log, traceback.format_exc(), "ERROR")
            self.root.after(0, self.download_failed, f"Error: {str(e)}")
    
    def download_success(self):
        """Handle successful download"""
        self.download_btn.config(state="normal", bg="#2196F3")
        self.update_status("Download completed!")
        self.log("✅ Download completed successfully!", "SUCCESS")
        self.progress_var.set(100)
        self.percent_label.config(text="100%")
        
        if messagebox.askyesno("Success", "Download completed!\n\nOpen download folder?"):
            self.open_folder()
    
    def download_failed(self, error_message):
        """Handle failed download"""
        self.download_btn.config(state="normal", bg="#2196F3")
        self.update_status("Download failed")
        self.progress_var.set(0)
        self.percent_label.config(text="0%")
        self.log(f"❌ Download failed: {error_message}", "ERROR")
        messagebox.showerror("Download Failed", error_message)
    
    def open_folder(self):
        """Open the download folder"""
        try:
            if sys.platform == 'win32':
                os.startfile(self.download_path)
            elif sys.platform == 'darwin':
                subprocess.run(['open', self.download_path])
            else:
                subprocess.run(['xdg-open', self.download_path])
        except Exception as e:
            messagebox.showerror("Error", f"Could not open folder: {str(e)}")

def main():
    root = tk.Tk()
    app = YouTubeDownloader(root)
    root.mainloop()

if __name__ == "__main__":
    main()