import os
import random
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, WebDriverException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# -----------------------------
# Variables Railway
# -----------------------------
THREADS_USERNAME = os.getenv("THREADS_USERNAME")
THREADS_PASSWORD = os.getenv("THREADS_PASSWORD")
POSTS_FOLDER = os.getenv("POSTS_FOLDER", "posts")
VIDEOS_FOLDER = os.getenv("VIDEOS_FOLDER", "videos")

MIN_INTERVAL_MINUTES = int(os.getenv("MIN_INTERVAL_MINUTES", 7))
MAX_INTERVAL_MINUTES = int(os.getenv("MAX_INTERVAL_MINUTES", 26))
MIN_PAUSE_MINUTES = int(os.getenv("MIN_PAUSE_MINUTES", 37))
MAX_PAUSE_MINUTES = int(os.getenv("MAX_PAUSE_MINUTES", 76))

# -----------------------------
# Selenium Headless Setup
# -----------------------------
chrome_options = Options()
chrome_options.add_argument("--headless")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("--window-size=1920,1080")

driver = webdriver.Chrome(options=chrome_options)

def login_threads():
    driver.get("https://www.threads.net/")

    # Connexion
    try:
        # Bouton Connexion principal
        WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Se connecter')]"))
        ).click()
        
        # Entrer Identifiant
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "username"))
        ).send_keys(THREADS_USERNAME)
        
        # Entrer Mot de passe
        driver.find_element(By.NAME, "password").send_keys(THREADS_PASSWORD)
        
        # Bouton se connecter
        driver.find_element(By.XPATH, "//button[contains(text(), 'Se connecter')]").click()
        
        # Attendre la page principale
        WebDriverWait(driver, 20).until(
            EC.presence_of_element_located((By.XPATH, "//div[contains(text(),'Quoi de neuf')]"))
        )
        print("✅ Connecté à Threads")
        
    except Exception as e:
        print(f"❌ Erreur login : {e}")
        driver.quit()
        raise

def post_thread():
    try:
        # Cliquer sur "Quoi de neuf"
        driver.find_element(By.XPATH, "//div[contains(text(),'Quoi de neuf')]").click()
        time.sleep(2)

        # Choisir un post aléatoire
        posts = os.listdir(POSTS_FOLDER)
        post_text = random.choice(posts)
        post_text_path = os.path.join(POSTS_FOLDER, post_text)
        with open(post_text_path, "r", encoding="utf-8") as f:
            text = f.read()

        # Entrer le texte
        driver.find_element(By.XPATH, "//textarea").send_keys(text)

        # Choisir média aléatoire
        media_files = os.listdir(VIDEOS_FOLDER)
        if media_files:
            media_path = os.path.join(VIDEOS_FOLDER, random.choice(media_files))
            driver.find_element(By.XPATH, "//input[@type='file']").send_keys(media_path)

        time.sleep(1)
        
        # Cliquer sur publier
        driver.find_element(By.XPATH, "//button[contains(text(),'Publier')]").click()
        print("✅ Post publié :", text[:30], "...")
        
    except NoSuchElementException as e:
        print(f"❌ Élément non trouvé : {e}")
    except WebDriverException as e:
        print(f"❌ Erreur Selenium : {e}")

def random_sleep():
    interval = random.randint(MIN_INTERVAL_MINUTES, MAX_INTERVAL_MINUTES) * 60
    pause = random.randint(MIN_PAUSE_MINUTES, MAX_PAUSE_MINUTES) * 60
    print(f"⏱ Prochain post dans {interval//60} min, pause longue {pause//60} min après.")
    time.sleep(interval)
    time.sleep(pause)

# -----------------------------
# Boucle principale 24/7
# -----------------------------
try:
    login_threads()
    while True:
        post_thread()
        random_sleep()
except KeyboardInterrupt:
    print("🛑 Arrêt manuel du bot")
finally:
    driver.quit()
