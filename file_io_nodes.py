import os
import re
import base64
import folder_paths
import nodes

class AnyFileLoader:
    """
    Charge n'importe quel fichier (PDF, ZIP, EXE...) depuis le dossier 'input' de ComfyUI
    et le convertit en chaîne Base64.
    """
    @classmethod
    def INPUT_TYPES(cls):
        input_dir = folder_paths.get_input_directory()
        files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
        return {
            "required": {
                "file": (sorted(files),),
            }
        }
    
    RETURN_TYPES = ("STRING", "INT")
    RETURN_NAMES = ("base64_string", "file_size")
    FUNCTION = "load_file"
    CATEGORY = "Orion4D_SecretAgent/FileIO"

    def load_file(self, file):
        input_dir = folder_paths.get_input_directory()
        file_path = os.path.join(input_dir, file)
        
        with open(file_path, "rb") as f:
            file_bytes = f.read()
            
        b64_str = base64.b64encode(file_bytes).decode('utf-8')
        print(f"📂 File Loaded: {file} ({len(file_bytes)} bytes)")
        return (b64_str, len(file_bytes))

def open_new_output_file(output_dir, filename_prefix, extension):
    """Creates a new file in the output folder and returns (file, path). Never replaces a file."""
    extension = extension.strip().lstrip(".")
    if not re.fullmatch(r"[A-Za-z0-9]+(\.[A-Za-z0-9]+)*", extension):
        raise ValueError("The extension can only contain letters and digits, such as zip or tar.gz")

    output_root = os.path.realpath(output_dir)
    folder, name = os.path.split(os.path.join(output_root, filename_prefix))
    folder = os.path.realpath(folder)
    if not name or "\0" in name or os.path.commonpath([output_root, folder]) != output_root:
        raise ValueError("The file name must stay in the output folder")

    counter = 0
    while True:
        suffix = f"_{counter}" if counter else ""
        path = os.path.join(folder, f"{name}{suffix}.{extension}")
        try:
            return open(path, "xb"), path
        except FileExistsError:
            counter += 1

class Base64ToFileSaver:
    """
    Reçoit une chaîne Base64 et la sauvegarde en tant que fichier original
    dans le dossier 'output' de ComfyUI.
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "base64_string": ("STRING", {"forceInput": True}),
                "filename_prefix": ("STRING", {"default": "Restored_File"}),
                "extension": ("STRING", {"default": "zip"}), # Sans le point
            }
        }
    
    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("save_path",)
    FUNCTION = "save_file"
    OUTPUT_NODE = True
    CATEGORY = "Orion4D_SecretAgent/FileIO"

    def save_file(self, base64_string, filename_prefix, extension):
        output_dir = folder_paths.get_output_directory()
        
        # Nettoyage de la chaîne (au cas où il y aurait des headers data:...)
        if "," in base64_string[:100]:
            base64_string = base64_string.split(",", 1)[1]
            
        try:
            file_bytes = base64.b64decode(base64_string)
        except Exception as e:
            print(f"❌ Base64 Decode Error: {e}")
            return ("Error",)

        # Génération nom unique
        f, output_path = open_new_output_file(output_dir, filename_prefix, extension)
        with f:
            f.write(file_bytes)
            
        print(f"💾 File Saved: {output_path} ({len(file_bytes)} bytes)")
        return (output_path,)

NODE_CLASS_MAPPINGS = {
    "Base64ToFileSaver": Base64ToFileSaver
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Base64ToFileSaver": "💾 Base64 to File Saver"
}