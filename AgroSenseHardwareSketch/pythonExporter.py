import os
import json
from PIL import Image, ImageDraw, ImageFont

def string_escaper():
    user_input = 'webpages/addSSID.html' #input("Enter a string or file path: ").strip()
    if os.path.isfile(user_input):
        try:
            with open(user_input, "r", encoding="utf-8") as f:
                content = f.read()
            escaped = json.dumps(content)
            print("Escaped file content:\n", escaped)
        except Exception as e:
            print("Error reading file:", e)
    else:
        escaped = json.dumps(user_input)
        print("Escaped string:\n", escaped)


def bmp_creator(inp):
    os.makedirs("./src", exist_ok=True)
    header_path = "./src/images.h"

    def rgb888_to_rgb565(r, g, b):
        return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)

    def write_to_header(name, data, w, h):
        with open(header_path, "a") as f:
            f.write(f"const uint16_t {name}[{w*h}] = {{\n")
            for i, val in enumerate(data):
                f.write(f"0x{val:04X}, ")
                if (i+1) % w == 0:
                    f.write("\n")
            f.write("};\n\n")

    if os.path.isfile(inp):
        img = Image.open(inp).convert("RGB")
        img = img.resize((16, 16))  # force 16x16
        pixels = list(img.getdata())
        rgb565_data = [rgb888_to_rgb565(r,g,b) for r,g,b in pixels]
        name = os.path.splitext(os.path.basename(inp))[0]
        write_to_header(name, rgb565_data, 16, 16)
        print(f"Image {inp} converted and saved as {name}[16*16]")

    elif len(inp) == 1:
        img = Image.new("RGB", (16, 16), (0,0,0))
        draw = ImageDraw.Draw(img)
        try:
            font = ImageFont.truetype("seguiemj.ttf", 14)  # Windows emoji font
        except:
            font = ImageFont.load_default()
        draw.text((0,0), inp, font=font, fill=(255,255,255))
        pixels = list(img.getdata())
        rgb565_data = [rgb888_to_rgb565(r,g,b) for r,g,b in pixels]
        name = f"emoji_{ord(inp)}"
        write_to_header(name, rgb565_data, 16, 16)
        print(f"Emoji {inp} converted and saved as {name}[16*16]")
    else:
        print("Invalid input: must be image path or single emoji character")

def menu():
    while True:
        print("\n--- Menu ---")
        print("1) String Escaper")
        print("2) BMP Creator")
        print("3) Exit")
        choice = "1"#input("Enter your choice: ").strip()

        if choice == "1":
            string_escaper()
            exit(0)
        elif choice == "2":
            inp = input("Enter image path or single emoji character: ").strip()
            bmp_creator(inp)
        elif choice == "3":
            print("Exiting program.")
            break
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    menu()
