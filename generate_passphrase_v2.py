import os
import math
import string
import random
import secrets  # Pour le "Vrai" aléatoire
from typing import List

# --- Constantes ---
AMBIGUOUS = set("Il1O0oB8S5Z2")
SYMBOLS_DEFAULT = "!@#$%^&*()_-+=[]{};:,.?/\\|~`"
CATEGORY = "Orion4D_SecretAgent/Encryption"

class GeneratePassphraseV2:
    """
    Générateur de Passphrase V2 (Universel).
    
    Modes de génération :
    1. 'Deterministic (Seed + Salt)': Le résultat dépend strictement du Seed. 
       Même Seed = Même Mot de passe.
       
    2. 'True Random (Ignore Seed)': Utilise la cryptographie du système (secrets).
       Le mot de passe change À CHAQUE FOIS, même si le seed reste fixe.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "generation_method": (
                    ["Deterministic (Seed + Salt)", "True Random (Ignore Seed)"], 
                    {"default": "Deterministic (Seed + Salt)"}
                ),
                "seed": ("INT", {"default": 0, "min": 0, "max": 0xffffffffffffffff}),
                "output_mode": (["random_chars", "diceware"], {"default": "random_chars"}),
            },
            "optional": {
                # --- Le Sel (Uniquement pour le mode Déterministe) ---
                "context_salt": ("STRING", {"multiline": False, "default": "Orion4D"}),
                
                # --- Options Random Chars ---
                "length": ("INT", {"default": 32, "min": 4, "max": 512}),
                "use_lowercase": ("BOOLEAN", {"default": True}),
                "use_uppercase": ("BOOLEAN", {"default": True}),
                "use_digits": ("BOOLEAN", {"default": True}),
                "use_symbols": ("BOOLEAN", {"default": True}),
                "exclude_ambiguous": ("BOOLEAN", {"default": True}),
                
                # --- Options Diceware ---
                "diceware_wordlist_path": ("STRING", {"default": "", "multiline": False}),
                "num_words": ("INT", {"default": 12, "min": 2, "max": 64}),
                "separator": ("STRING", {"default": "-", "multiline": False}),
                
                # --- Commun ---
                "extra_digits_suffix": ("INT", {"default": 0, "min": 0, "max": 10}),
            }
        }

    RETURN_TYPES = ("STRING", "FLOAT", "STRING")
    RETURN_NAMES = ("passphrase", "entropy_bits", "debug_info")
    FUNCTION = "generate"
    CATEGORY = CATEGORY

    # Cette méthode est CRUCIALE pour le mode "True Random"
    @classmethod
    def IS_CHANGED(cls, generation_method, seed, context_salt, **kwargs):
        if generation_method == "True Random (Ignore Seed)":
            # Retourne NaN pour forcer ComfyUI à recalculer à chaque fois (toujours changeant)
            return float("NaN")
        else:
            # En mode déterministe, on ne recalcule que si le Seed ou le Sel change
            return f"{seed}_{context_salt}"

    def generate(
        self, generation_method, seed, output_mode, context_salt,
        length, use_lowercase, use_uppercase, use_digits, use_symbols, exclude_ambiguous,
        diceware_wordlist_path, num_words, separator, extra_digits_suffix
    ):
        # 1. Choix du Moteur Aléatoire (RNG)
        if generation_method == "True Random (Ignore Seed)":
            # Random Total : Utilise le module 'secrets' (OS entropy)
            rng = secrets.SystemRandom()
            debug_msg = "Mode: True Random (Secure)"
        else:
            # Random Seed (Déterministe) : Utilise 'random' avec une graine fixe
            init_state = f"{seed}_{context_salt}"
            rng = random.Random(init_state)
            debug_msg = f"Mode: Deterministic | Seed: {seed} | Salt: {context_salt}"

        # 2. Logique Diceware
        if output_mode == "diceware":
            words = self._load_wordlist(diceware_wordlist_path)
            
            # Sélection des mots avec le RNG choisi
            picks = [rng.choice(words) for _ in range(num_words)]
            passphrase = separator.join(picks)
            
            # Suffixe numérique
            if extra_digits_suffix > 0:
                digits = "".join(str(rng.randint(0, 9)) for _ in range(extra_digits_suffix))
                passphrase += digits
                
            entropy = num_words * math.log2(len(words)) + extra_digits_suffix * math.log2(10)
            return (passphrase, entropy, debug_msg)

        # 3. Logique Random Chars
        else:
            charset = self._build_charset(use_lowercase, use_uppercase, use_digits, use_symbols, exclude_ambiguous)
            
            # Génération caractère par caractère avec le RNG choisi
            passphrase = "".join(rng.choice(charset) for _ in range(length))
            
            # Suffixe numérique
            if extra_digits_suffix > 0:
                digits = "".join(str(rng.randint(0, 9)) for _ in range(extra_digits_suffix))
                passphrase += digits
                
            entropy = length * math.log2(len(charset)) + extra_digits_suffix * math.log2(10)
            return (passphrase, entropy, debug_msg)

    # --- Utilitaires ---

    def _build_charset(self, lower, upper, digits, symbols, no_ambig):
        pool = ""
        if lower: pool += string.ascii_lowercase
        if upper: pool += string.ascii_uppercase
        if digits: pool += string.digits
        if symbols: pool += SYMBOLS_DEFAULT
        
        if no_ambig:
            pool = "".join([c for c in pool if c not in AMBIGUOUS])
            
        if not pool: pool = string.ascii_lowercase 
        return list(pool)

    def _load_wordlist(self, path):
        fallback = ["mot1", "mot2", "mot3", "mot4", "mot5", "mot6"] # Évite le crash si vide
        if not path or not os.path.exists(path):
            return fallback
        
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as f:
                words = [line.strip() for line in f if line.strip()]
            return words if len(words) > 10 else fallback
        except:
            return fallback

NODE_CLASS_MAPPINGS = {}
NODE_DISPLAY_NAME_MAPPINGS = {}