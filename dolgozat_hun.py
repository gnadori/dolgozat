import pywinctl as pwc
import time
import csv
import hashlib
import tkinter as tk
from tkinter import simpledialog, messagebox
from datetime import datetime
import threading
import os

# --- Beállítások ---
ELLENORZES_KOZ = 1 
futas = True # Globális jelző a háttérfolyamat leállításához

def nev_lekerese():
    root = tk.Tk()
    root.withdraw()
    nev = simpledialog.askstring("Vizsga Naplózó", "Kérlek, add meg a teljes nevedet:")
    if not nev or nev.strip() == "":
        messagebox.showerror("Hiba", "A név megadása kötelező a teszt megkezdéséhez!")
        exit()
    # Ékezetek és szóközök kezelése a fájlnévben
    biztonsagos_nev = nev.replace(" ", "_")
    return biztonsagos_nev

def ellenorzo_osszeg_generalas(fajl_utvonal):
    sha256_hash = hashlib.sha256()
    with open(fajl_utvonal, "rb") as f:
        for byte_blokk in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_blokk)
    return sha256_hash.hexdigest()

def hatter_naplozo(tanulo_neve, naplo_fajl):
    global futas
    utolso_ablak = None
    kezdes_ido = time.time()

    with open(naplo_fajl, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["Idobelyeg", "Alkalmazas_vagy_Weboldal_neve", "Idotartam_masodpercben"])

        while futas:
            try:
                aktualis_ablak = pwc.getActiveWindowTitle()
                
                if utolso_ablak is None:
                    utolso_ablak = aktualis_ablak
                    kezdes_ido = time.time()

                if aktualis_ablak != utolso_ablak:
                    eltelt_ido = round(time.time() - kezdes_ido, 2)
                    log_ido = datetime.now().strftime("%H:%M:%S")
                    writer.writerow([log_ido, utolso_ablak, eltelt_ido])
                    file.flush()
                    
                    utolso_ablak = aktualis_ablak
                    kezdes_ido = time.time()
                
                time.sleep(ELLENORZES_KOZ)
            except Exception:
                pass 

        # Utolsó ablak rögzítése a leállításkor
        eltelt_ido = round(time.time() - kezdes_ido, 2)
        writer.writerow([datetime.now().strftime("%H:%M:%S"), utolso_ablak, eltelt_ido])

def gui_inditas():
    global futas
    
    tanulo_neve = nev_lekerese()
    datum_idopont = datetime.now().strftime("%Y-%m-%d_%H-%M")
    naplo_fajl = f"Naplo_{tanulo_neve}_{datum_idopont}.csv"

    # Háttérfolyamat indítása
    naplozo_szal = threading.Thread(target=hatter_naplozo, args=(tanulo_neve, naplo_fajl), daemon=True)
    naplozo_szal.start()

    # Vezérlő ablak létrehozása
    ablak = tk.Tk()
    ablak.title("Dolgozat folyamatban")
    ablak.geometry("300x120")
    ablak.attributes("-topmost", True) # Mindig felül marad

    felirat = tk.Label(ablak, text=f"Naplózás aktív: {tanulo_neve.replace('_', ' ')}", pady=10)
    felirat.pack()

    def leallitas():
        global futas
        if messagebox.askyesno("Dolgozat befejezése", "Biztosan leállítod a naplózást és leadod a dolgozatot?"):
            futas = False
            time.sleep(1.5) # Idő a mentésre
            
            # Digitális pecsét (Checksum) hozzáadása
            hash_ertek = ellenorzo_osszeg_generalas(naplo_fajl)
            with open(naplo_fajl, mode='a', encoding='utf-8') as file:
                file.write(f"\n--- NE MODOSITSD AZ EZ ALATTI SOROKAT ---\n")
                file.write(f"ELLENORZO_OSSZEG:{hash_ertek}\n")
            
            messagebox.showinfo("Kész", f"Siker! A naplófájl elkészült:\n{naplo_fajl}\n\nEzt a fájlt küldd el a tanárnak!")
            ablak.destroy()

    leallitas_gomb = tk.Button(ablak, text="NAPLÓZÁST LEÁLLÍT ÉS MENT", command=leallitas, bg="#d32f2f", fg="white", font=('Helvetica', 10, 'bold'))
    leallitas_gomb.pack(pady=5)

    ablak.mainloop()

if __name__ == "__main__":
    gui_inditas()