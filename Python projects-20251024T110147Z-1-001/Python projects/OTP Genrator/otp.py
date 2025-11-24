import random
import customtkinter as ctk
from tkinter import messagebox

# App Window
app = ctk.CTk()
app.title("OTP Generator")
app.geometry("400x350")

ctk.set_appearance_mode("dark")  # Modes: "light" or "dark"
ctk.set_default_color_theme("green")  # Other options: "blue", "dark-blue"

# Function to generate OTP
def generate_otp():
    try:
        length = int(length_entry.get())
        if length <= 0:
            messagebox.showerror("Error", "Please enter a positive number!")
            return
        
        otp = ''.join([str(random.randint(0, 9)) for _ in range(length)])
        otp_label.configure(text=f"Your OTP: {otp}")
    except ValueError:
        messagebox.showerror("Error", "Please enter a valid number!")

# Title Label
title_label = ctk.CTkLabel(app, text="OTP Generator", font=("Arial", 22, "bold"))
title_label.pack(pady=20)

# Entry Label
length_label = ctk.CTkLabel(app, text="Enter OTP Length:", font=("Arial", 14))
length_label.pack(pady=5)

# Entry Box
length_entry = ctk.CTkEntry(app, width=120, placeholder_text="e.g. 4")
length_entry.pack(pady=5)

# Generate Button
generate_button = ctk.CTkButton(app, text="Generate OTP", command=generate_otp)
generate_button.pack(pady=20)

# OTP Display Label
otp_label = ctk.CTkLabel(app, text="", font=("Consolas", 20, "bold"), text_color="#00FFAA")
otp_label.pack(pady=10)

# Run the App
app.mainloop()

