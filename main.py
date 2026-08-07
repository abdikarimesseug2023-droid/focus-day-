import customtkinter as ctk

from dashboard import Dashboard


def main():
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = Dashboard()
    app.mainloop()


if __name__ == "__main__":
    main()
