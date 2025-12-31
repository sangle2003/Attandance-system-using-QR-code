import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import pandas as pd
import qrcode
import os
import subprocess
import sys
import cv2
from datetime import datetime
import numpy as np

# --- 💡 फाईलचा योग्य पत्ता शोधण्यासाठी ---
if getattr(sys, 'frozen', False):
    base_path = os.path.dirname(sys.executable)
else:
    base_path = os.path.dirname(os.path.abspath(__file__))

STUDENTS_CSV_PATH = os.path.join(base_path, "students.csv")
QR_FOLDER_PATH = os.path.join(base_path, "qrcodes")

# --- 🎨 DESIGN CONFIGURATION ---
BG_COLOR = "#f0f0f0"
FRAME_BG_COLOR = "#e7eaf6"
BUTTON_COLOR = "#38598b"
BUTTON_HOVER_COLOR = "#113f67"
BUTTON_TEXT_COLOR = "white"
TITLE_FONT = ("Helvetica", 16, "bold")
BODY_FONT = ("Helvetica", 10)
BUTTON_FONT = ("Helvetica", 10, "bold")

if not os.path.exists(QR_FOLDER_PATH):
    os.makedirs(QR_FOLDER_PATH)

# --- Core Functions (No changes) ---
def generate_single_qr(student_id, student_name):
    img = qrcode.make(str(student_id))
    file_path = os.path.join(QR_FOLDER_PATH, f"{student_name}_{student_id}.png")
    img.save(file_path)
    return file_path

def start_attendance_scanner():
    ATTENDANCE_CSV_PATH = os.path.join(base_path, f"attendance_{datetime.now().strftime('%Y-%m-%d')}.csv")
    try:
        students_df = pd.read_csv(STUDENTS_CSV_PATH)
        students_df['StudentID'] = students_df['StudentID'].astype(str)
        student_dict = students_df.set_index('StudentID')['Name'].to_dict()
    except FileNotFoundError:
        messagebox.showerror("Error", f"'{STUDENTS_CSV_PATH}' not found!")
        return
    if not os.path.exists(ATTENDANCE_CSV_PATH):
        with open(ATTENDANCE_CSV_PATH, 'w', newline='') as f:
            f.write('StudentID,Name,Timestamp\n')
    marked_today = set()
    if os.path.getsize(ATTENDANCE_CSV_PATH) > 0:
        try:
            attendance_df = pd.read_csv(ATTENDANCE_CSV_PATH)
            if not attendance_df.empty:
                marked_today.update(attendance_df['StudentID'].astype(str).tolist())
        except pd.errors.EmptyDataError: pass
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        messagebox.showerror("Camera Error", "Could not open video stream.")
        return
    detector = cv2.QRCodeDetector()
    last_detected_id = None
    while True:
        success, frame = cap.read()
        if not success: break
        cv2.putText(frame, "Press 'q' to quit", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        data, bbox, _ = detector.detectAndDecode(frame)
        if data and data != last_detected_id:
            last_detected_id = data
            student_id = data; color = (0, 0, 255)
            if student_id in marked_today: message = "Attendance Already Marked"
            elif student_id in student_dict:
                student_name = student_dict[student_id]
                timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                with open(ATTENDANCE_CSV_PATH, 'a', newline='') as f:
                    f.write(f"{student_id},{student_name},{timestamp}\n")
                marked_today.add(student_id)
                message = f"Welcome, {student_name}!"; color = (0, 255, 0)
            else:
                message = "Unknown Student ID"; color = (0, 165, 255)
            if bbox is not None:
                points = np.array(bbox[0], dtype=np.int32)
                cv2.polylines(frame, [points], True, color, 3)
                cv2.putText(frame, message, (points[0][0], points[0][1] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
        elif not data: last_detected_id = None
        cv2.imshow('QR Code Attendance Scanner (OpenCV)', frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): break
    cap.release()
    cv2.destroyAllWindows()

# --- GUI Application Class ---
class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Attendance System Manager")
        self.root.geometry("700x500")
        self.root.configure(bg=BG_COLOR)
        self.root.resizable(False, False)
        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure('TFrame', background=FRAME_BG_COLOR)
        style.configure('TLabel', background=FRAME_BG_COLOR, font=BODY_FONT)
        style.configure('Title.TLabel', font=TITLE_FONT, background=FRAME_BG_COLOR)
        style.configure('TButton', font=BUTTON_FONT, foreground=BUTTON_TEXT_COLOR, background=BUTTON_COLOR, borderwidth=0)
        style.map('TButton', background=[('active', BUTTON_HOVER_COLOR)])
        main_frame = ttk.Frame(root, padding="10", style='TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        list_frame = ttk.Frame(main_frame, style='TFrame')
        list_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        ttk.Label(list_frame, text="Students List", style='Title.TLabel').pack(pady=(0, 10))
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL)
        self.student_listbox = tk.Listbox(list_frame, height=15, font=BODY_FONT, yscrollcommand=scrollbar.set, bg="white", borderwidth=0, highlightthickness=0)
        scrollbar.config(command=self.student_listbox.yview)
        self.student_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        controls_frame = ttk.Frame(main_frame, style='TFrame')
        controls_frame.pack(side=tk.RIGHT, fill=tk.Y)
        ttk.Label(controls_frame, text="Management", style='Title.TLabel').pack(pady=(0, 20), anchor="center")
        self.add_student_button = ttk.Button(controls_frame, text="Add New Student", command=self.add_student, width=25)
        self.add_student_button.pack(pady=10, ipady=8)
        self.delete_student_button = ttk.Button(controls_frame, text="Delete Selected Student", command=self.delete_student, width=25)
        self.delete_student_button.pack(pady=10, ipady=8)
        self.show_qr_button = ttk.Button(controls_frame, text="Show Selected QR Code", command=self.show_qr_code, width=25)
        self.show_qr_button.pack(pady=10, ipady=8)
        self.start_scanner_button = ttk.Button(main_frame, text="START ATTENDANCE SCANNER", command=self.start_scanner, style='TButton')
        self.start_scanner_button.pack(side=tk.BOTTOM, pady=(20, 0), ipady=15, fill=tk.X)
        self.load_students()

    # (All other functions of the App class remain the same)
    def load_students(self):
        self.student_listbox.delete(0, tk.END)
        try:
            df = pd.read_csv(STUDENTS_CSV_PATH)
            for index, row in df.iterrows(): self.student_listbox.insert(tk.END, f" {row['StudentID']} - {row['Name']}")
        except (FileNotFoundError, pd.errors.EmptyDataError):
            with open(STUDENTS_CSV_PATH, 'w', newline='') as f: f.write("StudentID,Name\n")
    def add_student(self):
        name = simpledialog.askstring("Input", "Enter student's full name:", parent=self.root)
        if name and name.strip():
            try:
                df = pd.read_csv(STUDENTS_CSV_PATH)
                new_id = (df['StudentID'].max() + 1) if not df.empty else 101
                new_student = pd.DataFrame([{'StudentID': new_id, 'Name': name.strip()}])
                df = pd.concat([df, new_student], ignore_index=True)
                df.to_csv(STUDENTS_CSV_PATH, index=False)
                qr_path = generate_single_qr(new_id, name.strip())
                messagebox.showinfo("Success", f"Student '{name}' added with ID {new_id}.\nQR code saved to:\n{qr_path}")
                self.load_students()
            except Exception as e: messagebox.showerror("Error", f"Failed to add student: {e}")
    def delete_student(self):
        selected = self.student_listbox.curselection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a student to delete.")
            return
        selected_item = self.student_listbox.get(selected[0]).strip()
        student_id_to_delete = int(selected_item.split(' - ')[0])
        student_name_to_delete = selected_item.split(' - ')[1]
        if messagebox.askyesno("Confirm", f"Are you sure you want to delete {student_name_to_delete}?"):
            try:
                df = pd.read_csv(STUDENTS_CSV_PATH)
                df = df[df.StudentID != student_id_to_delete]
                df.to_csv(STUDENTS_CSV_PATH, index=False)
                qr_file_path = os.path.join(QR_FOLDER_PATH, f"{student_name_to_delete}_{student_id_to_delete}.png")
                if os.path.exists(qr_file_path): os.remove(qr_file_path)
                messagebox.showinfo("Success", f"Student '{student_name_to_delete}' has been deleted.")
                self.load_students()
            except Exception as e: messagebox.showerror("Error", f"Failed to delete student: {e}")
    def show_qr_code(self):
        selected = self.student_listbox.curselection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a student from the list first.")
            return
        selected_item = self.student_listbox.get(selected[0]).strip()
        student_id = selected_item.split(' - ')[0]
        student_name = selected_item.split(' - ')[1]
        qr_file_path = os.path.join(QR_FOLDER_PATH, f"{student_name}_{student_id}.png")
        if os.path.exists(qr_file_path):
            if sys.platform == "win32": os.startfile(qr_file_path)
            else:
                opener = "open" if sys.platform == "darwin" else "xdg-open"
                subprocess.run([opener, qr_file_path])
        else: messagebox.showerror("Error", f"QR Code file not found for {student_name}.\nPlease try adding the student again.")
    def start_scanner(self):
        self.root.destroy()
        start_attendance_scanner()

# --- 💡 नवीन बदल: ॲप सुरू करण्याची सुधारित पद्धत ---
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw() # मुख्य विंडो आधी लपवा

    # ॲप सुरू करण्यापूर्वी students.csv फाईल तपासा
    if not os.path.exists(STUDENTS_CSV_PATH):
        messagebox.showerror(
            "Fatal Error",
            f"Student data file not found!\n\nPlease make sure 'students.csv' is in the same folder as your application:\n\n{base_path}"
        )
        root.destroy()
        sys.exit() # एरर आल्यास प्रोग्रॅम पूर्णपणे बंद करा

    # जर फाईल सापडली, तरच ॲप सुरू करा
    root.deiconify() # आता मुख्य विंडो दाखवा
    app = App(root)
    root.mainloop()