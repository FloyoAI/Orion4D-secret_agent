import torch
import numpy as np
import io
from PIL import Image, ImageOps

# ==============================================================================
# 🩹 MONKEY PATCH PILLOW (CRUCIAL POUR AZTEC)
# ==============================================================================
# La librairie 'aztec-code-generator' est vieille et utilise 'Image.ANTIALIAS'
# qui n'existe plus dans Pillow 10+. On le réinjecte de force ici.
if not hasattr(Image, "ANTIALIAS"):
    Image.ANTIALIAS = Image.Resampling.LANCZOS
    Image.NEAREST = Image.Resampling.NEAREST

# ==============================================================================
# GESTION DES DÉPENDANCES
# ==============================================================================
SEGNO_AVAILABLE = False
AZTEC_AVAILABLE = False
ZXING_AVAILABLE = False

try:
    import segno
    SEGNO_AVAILABLE = True
except ImportError: pass

try:
    from aztec_code_generator import AztecCode
    AZTEC_AVAILABLE = True
except ImportError: pass

try:
    import zxingcpp
    ZXING_AVAILABLE = True
except ImportError: pass

def pil2tensor(image):
    return torch.from_numpy(np.array(image).astype(np.float32) / 255.0).unsqueeze(0)

# ==============================================================================
# 1. STANDARD QR GENERATOR (Via Segno - Top Qualité)
# ==============================================================================
class OrionQRGenerator:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "Orion4D Data"}),
                "qr_type": (["Standard QR (Auto)", "Micro QR (Auto)", "Version 1 (Old)", "Version 40 (Huge)"], {"default": "Standard QR (Auto)"}),
                "error_correction": (["L (7%)", "M (15%)", "Q (25%)", "H (30%)"], {"default": "H (30%)"}),
                "border": ("INT", {"default": 4, "min": 0, "max": 20}),
                "force_size": ("INT", {"default": 512, "min": 0, "max": 8192, "step": 64}),
                "dark_color": ("STRING", {"default": "#000000"}),
                "light_color": ("STRING", {"default": "#FFFFFF"}),
            }
        }
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("qr_image",)
    FUNCTION = "generate_qr"
    CATEGORY = "Orion4D_SecretAgent/QR-code"
    
    def generate_qr(self, text, qr_type, error_correction, border, force_size, dark_color, light_color):
        if not SEGNO_AVAILABLE: 
            raise ImportError("Librairie 'segno' manquante. (pip install segno pypng)")
        
        ec_map = {"L (7%)": "L", "M (15%)": "M", "Q (25%)": "Q", "H (30%)": "H"}
        ec = ec_map.get(error_correction, "H")
        
        micro = (qr_type == "Micro QR (Auto)")
        version = None
        if qr_type == "Version 1 (Old)": version = 1
        elif qr_type == "Version 40 (Huge)": version = 40
        
        try: 
            qr = segno.make(text, error=ec, version=version, micro=micro)
        except Exception as e:
            print(f"QR Fallback: {e}")
            qr = segno.make(text, error=ec)
        
        buffer = io.BytesIO()
        try:
            qr.save(buffer, kind='png', scale=1, border=border, dark=dark_color, light=light_color)
        except Exception as e:
             raise RuntimeError(f"Erreur Segno Save: {e}. (Installez pypng)")

        buffer.seek(0)
        pil_qr = Image.open(buffer).convert("RGB")
        
        # Resize Pixel Perfect
        if force_size > 0: 
            pil_qr = pil_qr.resize((force_size, force_size), resample=Image.NEAREST)
        else:
            w, h = pil_qr.size
            pil_qr = pil_qr.resize((w*10, h*10), resample=Image.NEAREST)
            
        return (pil2tensor(pil_qr),)

# ==============================================================================
# 2. AZTEC GENERATOR (Via aztec-code-generator + PATCH PILLOW)
# ==============================================================================
class OrionAztecGenerator:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "text": ("STRING", {"multiline": True, "default": "Aztec Code"}), 
                "size": ("INT", {"default": 512, "min": 64, "max": 4096, "step": 64}),
                "border": ("INT", {"default": 2, "min": 0, "max": 20}),
            }
        }
    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("aztec_image",)
    FUNCTION = "generate_aztec"
    CATEGORY = "Orion4D_SecretAgent/QR-code"
    
    def generate_aztec(self, text, size, border):
        if not AZTEC_AVAILABLE: 
            raise ImportError("Librairie 'aztec-code-generator' manquante.")
        
        try:
            # Génération avec l'ancienne librairie
            aztec = AztecCode(text)
            
            # Cette méthode plantait avant le patch "Image.ANTIALIAS"
            # module_size=1 pour avoir la base brute
            img = aztec.image(module_size=1, border=border)
            
            # Conversion en RGB
            img = img.convert("RGB")
            
            # Redimensionnement propre (Nearest) pour la taille demandée
            img = img.resize((size, size), resample=Image.NEAREST)
            
            return (pil2tensor(img),)
            
        except Exception as e:
            # Affiche l'erreur si le patch ne suffit pas
            raise RuntimeError(f"Erreur Aztec: {str(e)}")

# ==============================================================================
# 3. UNIVERSAL READER
# ==============================================================================
class OrionUniversalReader:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"image": ("IMAGE",)}}
    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("Result", "Info")
    FUNCTION = "decode_barcode"
    CATEGORY = "Orion4D_SecretAgent/QR-code"
    
    def decode_barcode(self, image):
        if not ZXING_AVAILABLE: return ("Erreur: zxingcpp manquant", "Error")
        img_np = (image[0].cpu().numpy() * 255).astype(np.uint8)
        
        if img_np.shape[2] == 3: pil_img = Image.fromarray(img_np).convert("L")
        else: pil_img = Image.fromarray(img_np[:,:,0]).convert("L")
            
        results = zxingcpp.read_barcodes(pil_img)
        if not results: return ("No Code Detected", "None")
        return (results[0].text, str(results[0].format))

# ==============================================================================
# 4. QR STATS
# ==============================================================================
class OrionQRStats:
    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"text": ("STRING", {"multiline": True, "forceInput": True})}}
    RETURN_TYPES = ("INT", "STRING", "STRING")
    RETURN_NAMES = ("count_int", "count_string", "QR_Specs_Info")
    FUNCTION = "analyze_text"
    CATEGORY = "Orion4D_SecretAgent/QR-code"

    def analyze_text(self, text):
        c = len(text)
        return (c, str(c), f"Caractères : {c}")

NODE_CLASS_MAPPINGS = {
    "OrionQRGenerator": OrionQRGenerator,
    "OrionAztecGenerator": OrionAztecGenerator,
    "OrionQRStats": OrionQRStats,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "OrionQRGenerator": "🟦 Generate QR Standard",
    "OrionAztecGenerator": "🔲 Generate Aztec Code",
    "OrionQRStats": "ℹ️ QR Stats & Specs Helper",
}