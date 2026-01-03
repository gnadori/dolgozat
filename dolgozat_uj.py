import pywinctl as pwc
import time
import csv
import hashlib
import tkinter as tk
from tkinter import simpledialog, messagebox
from datetime import datetime
import threading

# --- Configuration ---
CHECK_INTERVAL = 1 
running = True # Global flag to control the background logger

def get_student_name():
    root = tk.Tk()
    root.withdraw()
    name = simpledialog.askstring("Exam Logger", "Please enter your Full Name:")
    if not name or name.strip() == "":
        messagebox.showerror("Error", "Name is required to start the test.")
        exit()
    return name.replace(" ", "_")

def generate_checksum(file_path):
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        # We only hash the content, excluding the checksum line itself
        # To keep it simple for the DIY version, we'll hash the whole file 
        # BEFORE the checksum is appended.
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()

def background_logger(student_name, log_file):
    global running
    last_window = None
    start_time = time.time()

    with open(log_file, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["Timestamp", "App/Tab Title", "Duration (Seconds)"])

        while running:
            try:
                current_window = pwc.getActiveWindowTitle()
                
                if last_window is None:
                    last_window = current_window
                    start_time = time.time()

                if current_window != last_window:
                    duration = round(time.time() - start_time, 2)
                    log_time = datetime.now().strftime("%H:%M:%S")
                    writer.writerow([log_time, last_window, duration])
                    file.flush()
                    
                    last_window = current_window
                    start_time = time.time()
                
                time.sleep(CHECK_INTERVAL)
            except Exception:
                pass # Silently handle errors like switching to a window with no title

        # Final log entry when the student clicks "Stop"
        duration = round(time.time() - start_time, 2)
        writer.writerow([datetime.now().strftime("%H:%M:%S"), last_window, duration])

def start_gui():
    global running
    
    student_name = get_student_name()
    timestamp_str = datetime.now().strftime("%Y-%m-%d_%H-%M")
    log_file = f"Log_{student_name}_{timestamp_str}.csv"

    # Start the logger thread
    logger_thread = threading.Thread(target=background_logger, args=(student_name, log_file), daemon=True)
    logger_thread.start()

    # Create the Stop Button Window
    control_window = tk.Tk()
    control_window.title("Exam in Progress")
    control_window.geometry("250x100")
    control_window.attributes("-topmost", True) # Keeps it always visible

    label = tk.Label(control_window, text=f"Logging: {student_name}", pady=10)
    label.pack()

    def stop_logging():
        global running
        if messagebox.askyesno("Finish Exam", "Are you sure you want to stop logging and finish the exam?"):
            running = False
            time.sleep(1.5) # Give the thread a second to save the last entry
            
            # Apply Tamper Protection
            final_hash = generate_checksum(log_file)
            with open(log_file, mode='a', encoding='utf-8') as file:
                file.write(f"\n--- DO NOT EDIT BELOW THIS LINE ---\n")
                file.write(f"CHECKSUM:{final_hash}\n")
            
            messagebox.showinfo("Done", f"Success! Log saved as:\n{log_file}\n\nPlease submit this file now.")
            control_window.destroy()

    stop_button = tk.Button(control_window, text="STOP & SAVE LOG", command=stop_logging, bg="red", fg="white", font=('Helvetica', 10, 'bold'))
    stop_button.pack(pady=5)

    control_window.mainloop()

if __name__ == "__main__":
    start_gui()