import os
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
        filename = f"{filename_prefix}.{extension}"
        counter = 1
        while os.path.exists(os.path.join(output_dir, filename)):
            filename = f"{filename_prefix}_{counter}.{extension}"
            counter += 1
            
        output_path = os.path.join(output_dir, filename)
        
        with open(output_path, "wb") as f:
            f.write(file_bytes)
            
        print(f"💾 File Saved: {output_path} ({len(file_bytes)} bytes)")
        return (output_path,)

NODE_CLASS_MAPPINGS = {
    "Base64ToFileSaver": Base64ToFileSaver
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Base64ToFileSaver": "💾 Base64 to File Saver"
}