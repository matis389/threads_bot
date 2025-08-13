import os, random, time, logging
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import NoSuchElementException, WebDriverException

# -------- CONFIG --------
USERNAME = os.getenv("THREADS_USERNAME", "").strip()
PASSWORD = os.getenv("THREADS_PASSWORD", "").strip()

POSTS_FOLDER  = "posts"
IMAGES_FOLDER = "images"
VIDEOS_FOLDER = "videos"

MIN_POSTS = 50
MAX_POSTS = 65
POST_INTERVAL_MIN = 7 * 60
POST_INTERVAL_MAX = 26 * 60
BREAK_MIN = 37 * 60
BREAK_MAX = 76 * 60

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def make_driver():
    opts = Options()
    # Headless Chrome (Railway)
    opts.add_argument("--headless=new")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--disable-gpu")
    opts.add_argument("--window-size=1920,1080")
    # Si Chromium est à cet emplacement (Docker Debian/Ubuntu)
    if os.path.exists("/usr/bin/chromium"):
        opts.binary_location = "/usr/bin/chromium"
    elif os.path.exists("/usr/bin/chromium-browser"):
        opts.binary_location = "/usr/bin/chromium-browser"
    try:
        driver = webdriver.Chrome(options=opts)
        return driver
    except WebDriverException as e:
        logging.exception("Impossible de démarrer Chrome/ChromeDriver")
        raise

def safe_list(folder):
    try:
        return [f for f in os.listdir(folder) if not f.startswith(".")]
    except FileNotFoundError:
        return []

def get_random_text_and_media():
    texts = safe_list(POSTS_FOLDER)
    if not texts:
        return None, None
    text_file = random.choice(texts)
    with open(os.path.join(POSTS_FOLDER, text_file), "r", encoding="utf-8") as f:
        text = f.read().strip()

    # media: image 70% du temps si dispo, sinon vidéo si dispo
    media = None
    imgs = safe_list(IMAGES_FOLDER)
    vids = safe_list(VIDEOS_FOLDER)
    if imgs or vids:
        if imgs and random.random() < 0.7:
            media = os.path.join(IMAGES_FOLDER, random.choice(imgs))
        elif vids:
            media = os.path.join(VIDEOS_FOLDER, random.choice(vids))
    return text, media

def login_threads(driver):
    logging.info("Ouverture de la page de connexion Threads…")
    driver.get("https://www.threads.net/login")
    time.sleep(5)

    # Certains flux affichent "Log in with Instagram"
    try:
        for xpath in [
            "//button[contains(., 'Log in with Instagram')]",
            "//div[contains(., 'Log in with Instagram')]",
            "//button[contains(., 'Se connecter avec Instagram')]",
        ]:
            els = driver.find_elements(By.XPATH, xpath)
            if els:
                els[0].click()
                time.sleep(4)
                break
    except Exception:
        pass

    # Renseigner identifiants (plusieurs fallback)
    try:
        # champs classiques
        try:
            user = driver.find_element(By.NAME, "username")
            pwd  = driver.find_element(By.NAME, "password")
        except NoSuchElementException:
            # autres sélecteurs possibles
            user = driver.find_element(By.XPATH, '//input[@type="text" or @type="email"]')
            pwd  = driver.find_element(By.XPATH, '//input[@type="password"]')

        user.clear(); user.send_keys(USERNAME)
        pwd.clear();  pwd.send_keys(PASSWORD)
        time.sleep(1)

        # bouton connexion
        clicked = False
        for xp in [
            "//button[contains(., 'Log in')]",
            "//button[contains(., 'Se connecter')]",
            "//button[contains(., 'Connect')]",
        ]:
            try:
                driver.find_element(By.XPATH, xp).click()
                clicked = True
                break
            except Exception:
                continue
        if not clicked:
            # Entrée dans le champ mot de passe
            pwd.send_keys("\n")

        logging.info("Connexion envoyée, attente…")
        time.sleep(7)
        return True
    except Exception:
        logging.exception("Échec pendant la connexion")
        return False

def open_composer(driver):
    """Ouvre la fenêtre de création de post si nécessaire."""
    # Plusieurs stratégies : textarea direct, bouton "What's new", etc.
    try:
        # si textarea direct
        areas = driver.find_elements(By.TAG_NAME, "textarea")
        if areas:
            return areas[0]
    except Exception:
        pass

    for xpath in [
        "//button[contains(., \"+\")]",
        "//button[contains(., 'New post')]",
        "//button[contains(., 'Quoi de neuf')]",
        "//div[contains(., 'New post')]",
    ]:
        try:
            btns = driver.find_elements(By.XPATH, xpath)
            if btns:
                btns[0].click()
                time.sleep(2)
                break
        except Exception:
            pass

    # rechercher textarea après clic
    try:
        return driver.find_element(By.TAG_NAME, "textarea")
    except NoSuchElementException:
        return None

def publish_once(driver):
    text, media = get_random_text_and_media()
    if not text:
        logging.warning("Aucun fichier texte dans posts/. Ajoute des .txt.")
        return False

    try:
        driver.get("https://www.threads.net/")
        time.sleep(4)

        textarea = open_composer(driver)
        if not textarea:
            logging.warning("Impossible d’ouvrir l’éditeur de post.")
            return False

        textarea.clear()
        textarea.send_keys(text)
        time.sleep(1)

        if media:
            # essayer de trouver un input file
            try:
                file_inputs = driver.find_elements(By.XPATH, '//input[@type="file"]')
                if file_inputs:
                    file_inputs[0].send_keys(os.path.abspath(media))
                    logging.info("Média ajouté: %s", media)
                    time.sleep(3)
                else:
                    logging.warning("Pas d’input file visible — postera sans média.")
            except Exception as e:
                logging.warning("Ajout média impossible: %s", e)

        # Publier (plusieurs libellés possibles)
        published = False
        for label in ["Publish", "Publier", "Post", "Poster"]:
            try:
                btn = driver.find_element(By.XPATH, f'//button[contains(., "{label}")]')
                btn.click()
                published = True
                break
            except Exception:
                continue

        if not published:
            logging.warning("Bouton de publication introuvable.")
            return False

        logging.info("✅ Post publié (texte %d chars).", len(text))
        time.sleep(4)
        return True

    except Exception:
        logging.exception("Erreur pendant la publication")
        return False

def bot_loop():
    if not USERNAME or not PASSWORD:
        logging.error("THREADS_USERNAME / THREADS_PASSWORD non définis (variables d’environnement).")
        time.sleep(10)
        return

    driver = make_driver()
    ok = login_threads(driver)
    if not ok:
        logging.error("Connexion échouée. Arrêt.")
        driver.quit()
        return

    target = random.randint(MIN_POSTS, MAX_POSTS)
    posted = 0
    logging.info("Objectif de posts pour ce cycle: %d", target)

    while True:
        if posted >= target:
            pause = random.randint(BREAK_MIN, BREAK_MAX)
            logging.info("Cycle terminé. Pause longue: %d sec", pause)
            time.sleep(pause)
            target = random.randint(MIN_POSTS, MAX_POSTS)
            posted = 0
            logging.info("Nouvel objectif: %d", target)
            continue

        if publish_once(driver):
            posted += 1
        else:
            logging.info("Échec publication — attente 5 min et on retente.")
            time.sleep(300)

        wait = random.randint(POST_INTERVAL_MIN, POST_INTERVAL_MAX)
        logging.info("Pause entre posts: %d sec — progrès: %d/%d", wait, posted, target)
        time.sleep(wait)

if __name__ == "__main__":
    for d in (POSTS_FOLDER, IMAGES_FOLDER, VIDEOS_FOLDER):
        os.makedirs(d, exist_ok=True)
    bot_loop()

