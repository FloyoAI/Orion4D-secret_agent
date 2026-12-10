import os
import folder_paths

class SaveTextFile:
    """
    Sauvegarde du texte dans un fichier avec options avancées :
    - Choix du sous-dossier
    - Choix de l'extension
    - Mode Incrémental (001, 002...) ou Écraser
    """
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"forceInput": True, "multiline": True}),
                "filename": ("STRING", {"default": "Orion_Data"}),
                "sub_folder": ("STRING", {"default": "Orion_Outputs"}),
                "extension": ("STRING", {"default": "txt"}),
                "write_mode": (["Increment (Auto)", "Overwrite (Replace)"],),
            }
        }

    RETURN_TYPES = ()
    FUNCTION = "save_text"
    CATEGORY = "Orion4D_SecretAgent/FileIO"
    OUTPUT_NODE = True
    
    def save_text(self, text, filename, sub_folder, extension, write_mode):
        # 1. Gestion des Chemins
        output_dir = folder_paths.get_output_directory()
        
        # Nettoyage des entrées pour éviter les chemins illégaux
        safe_sub = "".join(c for c in sub_folder if c.isalnum() or c in "._-/\\")
        full_output_dir = os.path.join(output_dir, safe_sub)
        
        # Création du dossier s'il n'existe pas
        if not os.path.exists(full_output_dir):
            try:
                os.makedirs(full_output_dir)
            except Exception as e:
                print(f"⚠️ Erreur création dossier: {e}")
                full_output_dir = output_dir # Fallback sur la racine

        # 2. Nettoyage Extension et Nom
        safe_name = "".join(c for c in filename if c.isalnum() or c in "._-").strip()
        safe_ext = extension.strip().lstrip(".") # Enlève le point s'il est mis par l'utilisateur
        if not safe_ext: safe_ext = "txt"
        
        # 3. Logique Incrémentale vs Écrasement
        file_path = os.path.join(full_output_dir, f"{safe_name}.{safe_ext}")
        
        if write_mode == "Increment (Auto)":
            counter = 1
            # Tant que le fichier existe, on ajoute un compteur
            while os.path.exists(file_path):
                # Format : MonFichier_0001.txt
                file_path = os.path.join(full_output_dir, f"{safe_name}_{counter:04d}.{safe_ext}")
                counter += 1
        
        # 4. Écriture
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(text)
            print(f"💾 TXT Saved: {file_path}")
        except Exception as e:
            print(f"❌ Erreur sauvegarde TXT: {e}")
            
        return {}

NODE_CLASS_MAPPINGS = {
}

NODE_DISPLAY_NAME_MAPPINGS = {
}