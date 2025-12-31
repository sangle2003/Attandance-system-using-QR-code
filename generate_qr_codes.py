import qrcode
import pandas as pd
import os

# Create a folder to store QR codes if it doesn't exist
output_folder = "qrcodes"
if not os.path.exists(output_folder):
    os.makedirs(output_folder)

# Load the student data from the CSV file
try:
    df = pd.read_csv("students.csv")
except FileNotFoundError:
    print("Error: students.csv not found. Please create it first.")
    exit()

# Generate a QR code for each student
for index, row in df.iterrows():
    student_id = str(row['StudentID'])
    student_name = row['Name']
    
    # The data to be encoded in the QR code is the StudentID
    data = student_id
    
    # Create QR code instance
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=10,
        border=4,
    )
    
    # Add data and make the QR code
    qr.add_data(data)
    qr.make(fit=True)
    
    # Create an image from the QR code instance
    img = qr.make_image(fill_color="black", back_color="white")
    
    # Save the image
    file_path = os.path.join(output_folder, f"{student_name}_{student_id}.png")
    img.save(file_path)
    
    print(f"Successfully generated QR code for {student_name} ({student_id})")

print("\nAll QR codes have been generated in the 'qrcodes' folder.")