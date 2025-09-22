import tkinter as tk
from tkinter import ttk, messagebox
import csv
import os
import time
import subprocess
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import NoSuchElementException, ElementClickInterceptedException


CONFIG_FILE = "config.csv"
LOG_FILE = "applied_jobs.csv"


def save_config(email, password, keywords, location):
    with open(CONFIG_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["email", "password", "keywords", "location"])
        writer.writerow([email, password, keywords, location])


def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            return next(reader)
    return {"email": "", "password": "", "keywords": "", "location": ""}


def log_job(title, company, link):
    file_exists = os.path.exists(LOG_FILE)
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(["Job Title", "Company", "Link"])
        writer.writerow([title, company, link])


def view_logs():
    if not os.path.exists(LOG_FILE):
        messagebox.showinfo("Logs", "No jobs have been applied to yet.")
        return

    try:
        if os.name == "nt":  # Windows
            os.startfile(LOG_FILE)
        elif os.name == "posix":  # Mac/Linux
            subprocess.call(["open", LOG_FILE])
    except Exception as e:
        messagebox.showerror("Error", f"Could not open logs: {e}")


def run_bot():
    config = load_config()
    email = config["email"]
    password = config["password"]
    keywords = config["keywords"]
    location = config["location"]

    if not email or not password or not keywords or not location:
        messagebox.showerror("Error", "Please complete all fields in the configuration.")
        return

    driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()))
    driver.get("https://www.linkedin.com/login")
    time.sleep(2)

    # Login
    driver.find_element(By.ID, "username").send_keys(email)
    driver.find_element(By.ID, "password").send_keys(password, Keys.RETURN)
    time.sleep(3)

    # Job search
    driver.get("https://www.linkedin.com/jobs/")
    time.sleep(2)
    driver.find_element(By.CSS_SELECTOR, "input.jobs-search-box__text-input").send_keys(keywords)
    location_box = driver.find_elements(By.CSS_SELECTOR, "input.jobs-search-box__text-input")[1]
    location_box.clear()
    location_box.send_keys(location, Keys.RETURN)
    time.sleep(3)

    jobs = driver.find_elements(By.CLASS_NAME, "job-card-container--clickable")

    for job in jobs:
        try:
            job.click()
            time.sleep(2)

            # Extract job info
            try:
                title = driver.find_element(By.CLASS_NAME, "jobs-unified-top-card__job-title").text
            except NoSuchElementException:
                title = "Unknown"
            try:
                company = driver.find_element(By.CLASS_NAME, "jobs-unified-top-card__company-name").text
            except NoSuchElementException:
                company = "Unknown"
            link = driver.current_url

            # Look for Easy Apply
            try:
                easy_apply = driver.find_element(By.XPATH, "//button[contains(@class, 'jobs-apply-button')]")
                easy_apply.click()
                time.sleep(2)

                # Submit if it's single step
                submit_button = driver.find_element(By.XPATH, "//button[contains(@aria-label, 'Submit application')]")
                submit_button.click()
                time.sleep(2)

                log_job(title, company, link)
                print(f"✅ Applied to {title} at {company}")

                # Close dialog
                close_button = driver.find_element(By.XPATH, "//button[@aria-label='Dismiss']")
                close_button.click()
                time.sleep(1)

            except (NoSuchElementException, ElementClickInterceptedException):
                print(f"⏭ Skipped {title} at {company} (No Easy Apply)")

        except Exception as e:
            print(f"⚠️ Error with job: {e}")

    driver.quit()
    messagebox.showinfo("Done", "Job applications finished!")


def open_config_ui():
    config = load_config()

    root = tk.Tk()
    root.title("LinkedIn Auto Apply Bot")

    tk.Label(root, text="LinkedIn Email:").grid(row=0, column=0, sticky="w")
    email_entry = tk.Entry(root, width=40)
    email_entry.grid(row=0, column=1)
    email_entry.insert(0, config["email"])

    tk.Label(root, text="LinkedIn Password:").grid(row=1, column=0, sticky="w")
    password_entry = tk.Entry(root, width=40, show="*")
    password_entry.grid(row=1, column=1)
    password_entry.insert(0, config["password"])

    tk.Label(root, text="Job Keywords:").grid(row=2, column=0, sticky="w")
    keywords_entry = tk.Entry(root, width=40)
    keywords_entry.grid(row=2, column=1)
    keywords_entry.insert(0, config["keywords"])

    tk.Label(root, text="Location:").grid(row=3, column=0, sticky="w")
    location_entry = tk.Entry(root, width=40)
    location_entry.grid(row=3, column=1)
    location_entry.insert(0, config["location"])

    def save_and_run():
        save_config(email_entry.get(), password_entry.get(),
                    keywords_entry.get(), location_entry.get())
        run_bot()

    ttk.Button(root, text="Save & Run Bot", command=save_and_run).grid(row=4, column=0, pady=10)
    ttk.Button(root, text="View Logs", command=view_logs).grid(row=4, column=1, pady=10)

    root.mainloop()


if __name__ == "__main__":
    open_config_ui()
