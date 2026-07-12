import os
import sys
import hashlib
import zipfile
import configparser
import threading
import time
from pathlib import Path

import customtkinter as ctk
from tkinter import filedialog, messagebox

VER = "V1.7.6"
MAIN_TITLE = f"Packinator {VER} (Python Port)"

# Set appearance mode and color theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

# Constants
GiB = 1073741824
MiB = 1048576

class PackinatorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title(MAIN_TITLE)
        self.geometry("620x280")
        self.resizable(False, False)
        
        # Application data directory
        if sys.platform == "win32":
            appdata = os.environ.get("APPDATA", os.path.expanduser("~"))
            self.pak_data_dir = os.path.join(appdata, "Pakinator")
        else:
            self.pak_data_dir = os.path.join(os.path.expanduser("~"), ".config", "Pakinator")
            
        os.makedirs(self.pak_data_dir, exist_ok=True)
        self.ini_path = os.path.join(self.pak_data_dir, "Pakinator.ini")
        
        self.config = configparser.ConfigParser()
        self.load_config()
        
        self.started = False
        self.start_time = 0
        
        self.build_gui()
        
    def load_config(self):
        if os.path.exists(self.ini_path):
            self.config.read(self.ini_path)
        else:
            self.config["Last"] = {
                "PackName": "BeamMPModPack1",
                "In": "InputPath UnSet",
                "Out": "OutputPath UnSet"
            }
            self.config["Config"] = {
                "ShowTooltip": "1",
                "FollowTooltip": "0",
                "DebugTT": "0",
                "DebugTTSleep": "10",
                "MaxPackSize": "4058744094"
            }
            self.save_config()

    def save_config(self):
        with open(self.ini_path, 'w') as configfile:
            self.config.write(configfile)

    def wset(self, section, key, val):
        if section not in self.config:
            self.config[section] = {}
        self.config[section][key] = str(val)
        self.save_config()

    def rset(self, section, key, default=""):
        try:
            return self.config[section][key]
        except KeyError:
            return default

    def build_gui(self):
        # Pack Name
        ctk.CTkLabel(self, text="Pack Name:").place(x=80, y=16)
        self.pack_name_var = ctk.StringVar(value=self.rset("Last", "PackName"))
        self.pack_name_entry = ctk.CTkEntry(self, textvariable=self.pack_name_var, width=344, fg_color="#303030")
        self.pack_name_entry.place(x=160, y=16)
        
        # Input Folder
        ctk.CTkLabel(self, text="Input Folder (mod zips):").place(x=10, y=64)
        self.in_var = ctk.StringVar(value=self.rset("Last", "In"))
        self.in_entry = ctk.CTkEntry(self, textvariable=self.in_var, width=344, fg_color="#303030")
        self.in_entry.place(x=160, y=64)
        self.in_btn = ctk.CTkButton(self, text="Browse", width=80, fg_color="#303030", text_color="#808080", command=self.browse_in)
        self.in_btn.place(x=520, y=64)
        
        # Output Folder
        ctk.CTkLabel(self, text="Output Folder (pack zips):").place(x=10, y=108)
        self.out_var = ctk.StringVar(value=self.rset("Last", "Out"))
        self.out_entry = ctk.CTkEntry(self, textvariable=self.out_var, width=344, fg_color="#303030")
        self.out_entry.place(x=160, y=108)
        self.out_btn = ctk.CTkButton(self, text="Browse", width=80, fg_color="#303030", text_color="#808080", command=self.browse_out)
        self.out_btn.place(x=520, y=108)
        
        # Progress Bar
        self.progress = ctk.CTkProgressBar(self, width=539, height=34, fg_color="#808080", progress_color="#FF9800")
        self.progress.set(0)
        self.progress.place(x=40, y=150)
        
        # Checkboxes
        self.show_tooltip_var = ctk.IntVar(value=int(self.rset("Config", "ShowTooltip", "1")))
        self.cb1 = ctk.CTkCheckBox(self, text="Show Tooltip", variable=self.show_tooltip_var)
        self.cb1.place(x=16, y=204)
        
        self.follow_mouse_var = ctk.IntVar(value=int(self.rset("Config", "FollowTooltip", "0")))
        self.cb2 = ctk.CTkCheckBox(self, text="├ Follow Mouse", variable=self.follow_mouse_var)
        self.cb2.place(x=16, y=228)
        
        self.debug_var = ctk.IntVar(value=int(self.rset("Config", "DebugTT", "0")))
        self.cb3 = ctk.CTkCheckBox(self, text="└ Debug", variable=self.debug_var)
        self.cb3.place(x=16, y=252)

        # Max Pack Size Slider
        self.max_size_val = float(self.rset("Config", "MaxPackSize", str(4058744094)))
        self.slider = ctk.CTkSlider(self, from_=300, to=399, width=256, command=self.slider_event)
        self.slider.set((self.max_size_val / GiB) * 100)
        self.slider.place(x=248, y=220)
        
        self.slider_label = ctk.CTkLabel(self, text=f"Max Pack Size: {self.max_size_val/GiB:.2f} GiB")
        self.slider_label.place(x=314, y=190)

        # Packinate Button
        self.pack_btn = ctk.CTkButton(self, text="Packinate", width=90, height=31, fg_color="#303030", text_color="#808080", command=self.packinate)
        self.pack_btn.place(x=520, y=198)

        # Status / Title updates
        self.status_label = ctk.CTkLabel(self, text="")
        self.status_label.place(x=160, y=190)

    def browse_in(self):
        folder = filedialog.askdirectory(initialdir=self.in_var.get())
        if folder:
            self.in_var.set(folder)
            self.wset("Last", "In", folder)

    def browse_out(self):
        folder = filedialog.askdirectory(initialdir=self.out_var.get(), mustexist=False)
        if folder:
            self.out_var.set(folder)
            self.wset("Last", "Out", folder)

    def slider_event(self, value):
        size = (value / 100) * GiB
        self.max_size_val = size
        self.slider_label.configure(text=f"Max Pack Size: {size/GiB:.2f} GiB")

    def set_gui_state(self, state):
        mode = "normal" if state else "disabled"
        self.pack_name_entry.configure(state=mode)
        self.in_entry.configure(state=mode)
        self.in_btn.configure(state=mode)
        self.out_entry.configure(state=mode)
        self.out_btn.configure(state=mode)
        self.slider.configure(state=mode)
        self.pack_btn.configure(state=mode)

    def hash_file(self, filepath):
        h = hashlib.md5()
        with open(filepath, 'rb') as f:
            while chunk := f.read(1024*1024):
                h.update(chunk)
        return h.hexdigest()

    def packinate(self):
        self.set_gui_state(False)
        self.pack_btn.configure(text="Packinating")
        
        self.wset("Last", "PackName", self.pack_name_var.get())
        self.wset("Last", "In", self.in_var.get())
        self.wset("Last", "Out", self.out_var.get())
        self.wset("Config", "ShowTooltip", self.show_tooltip_var.get())
        self.wset("Config", "FollowTooltip", self.follow_mouse_var.get())
        self.wset("Config", "DebugTT", self.debug_var.get())
        self.wset("Config", "MaxPackSize", self.max_size_val)

        threading.Thread(target=self.packinate_thread, daemon=True).start()

    def update_status(self, text, progress=None):
        def _update():
            self.status_label.configure(text=text)
            self.title(f"{MAIN_TITLE} - {text}")
            if progress is not None:
                self.progress.set(progress)
        self.after(0, _update)

    def packinate_thread(self):
        self.started = True
        self.start_time = time.time()
        
        pack_name = self.pack_name_var.get()
        in_dir = self.in_var.get()
        out_dir = self.out_var.get()
        
        os.makedirs(out_dir, exist_ok=True)
        
        if not os.path.isdir(in_dir) or not os.path.isdir(out_dir):
            self.after(0, lambda: messagebox.showerror("Error", "Invalid Input or Output Directory"))
            self.finish_packinate()
            return
            
        zip_files = [os.path.join(in_dir, f) for f in os.listdir(in_dir) if f.lower().endswith(".zip")]
        mod_total = len(zip_files)
        
        if mod_total == 0:
            self.after(0, lambda: messagebox.showinfo("Done", "No ZIP files found in input directory."))
            self.finish_packinate()
            return

        prog_total = mod_total * 2
        prog_index = 0

        unsorted_mods = []

        # 1. Calculate Sizes
        for filepath in zip_files:
            filename = os.path.basename(filepath)
            filename_no_ext = os.path.splitext(filename)[0]
            paksize_file = os.path.join(in_dir, f"{filename_no_ext}.paksize")
            
            self.update_status(f"Calculating Mod Size: {filename}", prog_index / prog_total)
            
            pak_config = configparser.ConfigParser()
            paksize_found = os.path.exists(paksize_file)
            
            calculated_hash = self.hash_file(filepath)
            calculated_size = 0
            
            if paksize_found:
                pak_config.read(paksize_file)
                if pak_config.has_section("File") and pak_config.get("File", "Hash", fallback="") == calculated_hash:
                    calculated_size = int(pak_config.get("File", "Size", fallback="0"))
                else:
                    paksize_found = False
            
            if not paksize_found:
                # We need to compute the repacked size. 
                self.update_status(f"Repacking to find size: {filename}", prog_index / prog_total)
                temp_zip = os.path.join(out_dir, f"temp_{filename}")
                self.copy_zip_contents(filepath, temp_zip)
                calculated_size = os.path.getsize(temp_zip)
                os.remove(temp_zip)
                
                pak_config["File"] = {
                    "Size": str(calculated_size),
                    "Hash": str(calculated_hash)
                }
                pak_config["Deltas"] = {"Count": "0"}
                with open(paksize_file, 'w') as f:
                    pak_config.write(f)
                    
            unsorted_mods.append({
                "ZipName": filename,
                "ZipNameNoExt": filename_no_ext,
                "Size": calculated_size,
                "Hash": calculated_hash,
                "FullPath": filepath,
                "PakSizeFile": paksize_file,
                "Processed": False
            })
            prog_index += 1

        # 2. Sort mods by size
        sorted_mods = sorted(unsorted_mods, key=lambda x: x["Size"], reverse=True)
        
        # 3. Packinating
        pack_part_index = 1
        pack_zip = os.path.join(out_dir, f"{pack_name}_Part{pack_part_index}.zip")
        pack_zip_contents_file = os.path.join(out_dir, f"{pack_name}_Part{pack_part_index}_Contents.txt")
        
        # Clean old packs
        self.update_status("Cleaning old packs...", prog_index / prog_total)
        for f in os.listdir(out_dir):
            if f.startswith(f"{pack_name}_Part") and (f.endswith(".zip") or f.endswith("_Contents.txt")):
                try:
                    os.remove(os.path.join(out_dir, f))
                except:
                    pass

        real_mod_index = 0
        mod_zip_index = len(sorted_mods)
        
        while True:
            all_processed = all(m["Processed"] for m in sorted_mods)
            if all_processed:
                break
                
            if real_mod_index >= mod_zip_index:
                real_mod_index = 0
                pack_part_index += 1
                pack_zip = os.path.join(out_dir, f"{pack_name}_Part{pack_part_index}.zip")
                pack_zip_contents_file = os.path.join(out_dir, f"{pack_name}_Part{pack_part_index}_Contents.txt")
                
            mod = sorted_mods[real_mod_index]
            
            if mod["Processed"]:
                real_mod_index += 1
                continue
                
            self.update_status(f"Processing {mod['ZipName']}", prog_index / prog_total)
            
            if not os.path.exists(pack_zip):
                self.update_status(f"Creating new pack zip {pack_name}_Part{pack_part_index}", prog_index / prog_total)
                self.copy_zip_contents(mod["FullPath"], pack_zip)
                with open(pack_zip_contents_file, 'a') as f:
                    f.write(mod["ZipName"] + "\n")
                mod["Processed"] = True
                prog_index += 1
                real_mod_index += 1
                continue
                
            pack_zip_size = os.path.getsize(pack_zip)
            
            pak_config = configparser.ConfigParser()
            pak_config.read(mod["PakSizeFile"])
            delta_count = int(pak_config.get("Deltas", "Count", fallback="0"))
            
            if delta_count > 0:
                mod_size_test = int(pak_config.get("Deltas", "Avg", fallback=str(mod["Size"])))
            else:
                mod_size_test = mod["Size"]
                
            new_pack_zip_size = pack_zip_size + mod_size_test
            
            if new_pack_zip_size > self.max_size_val:
                self.update_status(f"{mod['ZipName']} too big for current pack", prog_index / prog_total)
                if real_mod_index == mod_zip_index - 1:
                    real_mod_index = mod_zip_index # trigger reset
                else:
                    real_mod_index += 1
                continue
                
            self.update_status(f"Adding {mod['ZipName']} to {pack_name}_Part{pack_part_index}", prog_index / prog_total)
            last_pack_size = pack_zip_size
            self.copy_zip_contents(mod["FullPath"], pack_zip)
            with open(pack_zip_contents_file, 'a') as f:
                f.write(mod["ZipName"] + "\n")
                
            # Resolve Deltas
            delta_count += 1
            diff = os.path.getsize(pack_zip) - last_pack_size
            pak_config["Deltas"]["Count"] = str(delta_count)
            pak_config["Deltas"][str(delta_count)] = str(diff)
            
            total_deltas = sum(int(pak_config.get("Deltas", str(i))) for i in range(1, delta_count + 1))
            avg_delta = total_deltas // delta_count
            pak_config["Deltas"]["Avg"] = str(avg_delta)
            
            with open(mod["PakSizeFile"], 'w') as f:
                pak_config.write(f)
                
            mod["Processed"] = True
            prog_index += 1
            real_mod_index += 1

        elapsed = time.time() - self.start_time
        mins, secs = divmod(int(elapsed), 60)
        self.update_status(f"Finished in {mins}:{secs:02d}", 1.0)
        
        self.after(0, lambda: messagebox.showinfo("Done", f"{pack_name} Repackinateification took {mins}:{secs:02d}"))
        self.finish_packinate()

    def copy_zip_contents(self, source_zip, target_zip):
        mode = 'a' if os.path.exists(target_zip) else 'w'
        with zipfile.ZipFile(source_zip, 'r') as src:
            with zipfile.ZipFile(target_zip, mode, compression=zipfile.ZIP_DEFLATED, compresslevel=9) as dst:
                for item in src.infolist():
                    dst.writestr(item, src.read(item.filename))

    def finish_packinate(self):
        self.started = False
        def _enable():
            self.set_gui_state(True)
            self.pack_btn.configure(text="Packinate")
            self.title(MAIN_TITLE)
        self.after(0, _enable)

if __name__ == "__main__":
    app = PackinatorApp()
    app.mainloop()
