<div align="center">

# LockerLog

**Locker Rental and Tracking System**

Request, approve, and track school lockers, with every action recorded.

<sub>Python (Flask) · Jinja2 · Tailwind CSS · JavaScript · MySQL 8.0.19+</sub>

[Features](#features) · [Setup](#choose-your-setup) · [Accounts](#sample-accounts) · [Demo](#quick-demo) · [Troubleshooting](#troubleshooting) · [Structure](#project-structure)

<sub>October 2026</sub>

</div>

---

## Features

| Feature | Description |
|---|---|
| **Browse lockers** | By building and floor: COECSA, Sotero, JPL (210 lockers in total) |
| **Rental requests** | Submit, view, and cancel requests |
| **Automatic fees** | Prorated daily rate |
| **Admin dashboard** | Approve or reject requests, release lockers, change the daily rate |
| **Maintenance page** | Mark lockers as *Under Maintenance* |
| **Role-based access** | Student, Professor/Staff, Maintenance, Administrator |
| **Activity log** | Includes blocked attempts |
| **Database-level rules** | For example, one pending request per user |

---

## Choose Your Setup

| | Setup | Best for | Follow |
|:-:|---|---|---|
| **A** | **VS Code** | Most users on Windows. Easiest to follow. | [Part 1](#part-1--install-the-required-software-windows) → [Part 2A](#part-2a--run-with-vs-code) |
| **B** | **PowerShell only** | You do not want to install VS Code. | [Part 1](#part-1--install-the-required-software-windows) → [Part 2B](#part-2b--run-with-powershell-only) |
| **C** | **GitHub Codespaces** | Any computer with a browser. Nothing to install locally. | [Part 2C](#part-2c--run-in-github-codespaces) only |

> [!NOTE]
> Setups A and B need the software in **Part 1**. Setup C does not.

---

## Part 1 – Install the Required Software (Windows)

You only do this once. Skip any software you already have.

| Software | Version | Download |
|---|---|---|
| Python | 3.10 or newer | https://www.python.org/downloads/ |
| MySQL Server | 8.0.19 or newer | https://dev.mysql.com/downloads/installer/ |
| Visual Studio Code | Any recent version (Setup A only) | https://code.visualstudio.com |

### 1.1 Install Python

1. Go to https://www.python.org/downloads/ and click **Download Python**.
2. Run the installer.
3. On the first screen, **tick "Add python.exe to PATH"** (bottom of the window). This is important.
4. Click **Install Now** and wait until it says *Setup was successful*.
5. Open **PowerShell** (press the Windows key, type `PowerShell`, press Enter) and check:

   ```powershell
   python --version
   ```

   You should see something like `Python 3.13.x`. If you see *"python is not recognized"*, close PowerShell and open it again. If it still fails, reinstall Python and make sure step 3 is ticked.

### 1.2 Install MySQL Server

1. Go to https://dev.mysql.com/downloads/installer/ and download **MySQL Installer for Windows** (the larger file, `mysql-installer-community`).
2. Run it and choose **Custom**, then click **Next**.
3. Add **MySQL Server 8.x** to the list of products to install (expand *MySQL Servers → MySQL Server → MySQL Server 8.x*, then click the green arrow). You do not need the other products.
4. Click **Next** → **Execute** and wait for the install to finish.
5. In the configuration screens, keep the defaults (Port `3306`, *Development Computer*) until you reach **Accounts and Roles**.
6. Set a **MySQL Root Password** and **write it down**. You will need it every time you start the app.
7. Keep the rest as default. On the *Windows Service* screen, leave **Start the MySQL Server at System Startup** ticked, so MySQL runs automatically.
8. Click **Execute** → **Finish**.
9. Check the install folder name, because it is used in later commands:

   ```powershell
   ls "C:\Program Files\MySQL"
   ```

   You should see a folder such as `MySQL Server 8.0` (it may be `MySQL Server 8.4`). Use that exact name wherever the guide says `MySQL Server 8.0`.

### 1.3 Install Visual Studio Code (Setup A only)

1. Go to https://code.visualstudio.com and click **Download for Windows**.
2. Run the installer. Tick **Add to PATH** and **Open with Code** when asked.
3. Finish and open VS Code once to confirm it works.

### 1.4 Get the project files

Pick one:

- **From a ZIP file:** right-click the downloaded `LockerLog-main.zip` → **Extract All…** → **Extract**. Open the extracted folder and check that you can see `app.py` and `requirements.txt` directly inside it. If you only see another `LockerLog-main` folder, open that one. **This is the project folder.**
- **From GitHub with Git:** install Git from https://git-scm.com, then run:

  ```powershell
  git clone https://github.com/<your-username>/LockerLog.git
  ```

Tip: move the project folder somewhere simple, such as `C:\Users\<you>\Documents\LockerLog`. Avoid very long paths.

---

## Part 2A – Run with VS Code

Complete [Part 1](#part-1--install-the-required-software-windows) first.

### Step 1. Open the project folder

1. Open VS Code.
2. Click **File → Open Folder…**.
3. Select the project folder (the one that directly contains `app.py`) and click **Select Folder**.
4. If VS Code asks *"Do you trust the authors of the files in this folder?"*, click **Yes, I trust the authors**.
5. The left sidebar (Explorer) should list `app.py`, `schema.sql`, `seed.py`, and other files. If it does not, you opened the wrong folder. Repeat from step 2.

### Step 2. Install the Python extension

1. Click the **Extensions** icon in the left bar (four squares) or press `Ctrl + Shift + X`.
2. Search for **Python** and install the one published by **Microsoft**.
3. Wait until the install finishes.

### Step 3. Open the terminal

1. Click **Terminal → New Terminal** (shortcut: `` Ctrl + ` ``).
2. The terminal opens at the bottom, inside the project folder, so no `cd` is needed.
3. Check that the shell is **PowerShell**. The panel on the right of the terminal should say `powershell`. If it shows something else (for example `cmd`), click the **down arrow** beside the **+** button and choose **PowerShell**.

### Step 4. Create a virtual environment (recommended)

A virtual environment keeps this project's packages separate from the rest of your computer.

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

When it works, the terminal line starts with `(venv)`.

- If VS Code shows a popup *"We noticed a new environment has been created. Do you want to select it…"*, click **Yes**.
- If PowerShell shows *"running scripts is disabled on this system"*, run this once, then repeat the activate command:

  ```powershell
  Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
  ```

  Type `Y` and press Enter when asked.

### Step 5. Install the dependencies

```powershell
pip install -r requirements.txt
```

This installs Flask and the MySQL connector. Wait until you see `Successfully installed …`.

### Step 6. Create the database

Run this command exactly as written (change `MySQL Server 8.0` if your folder name is different):

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p -e "source schema.sql"
```

- The terminal shows `Enter password:`. Type your MySQL root password and press Enter.
- If it finishes with no message, it worked. The database `lockerlog` now exists.

> [!TIP]
> Nothing appears while you type a password. That is normal.

### Step 7. Load the starting data

```powershell
python seed.py
```

- The terminal asks `MySQL password for root@localhost:`. Type your password and press Enter.
- It should print `Seeded.` (210 lockers, 2 semesters, and 4 sample accounts).

### Step 8. Start the application

```powershell
flask --app app run --debug
```

- Type your MySQL password again if the terminal asks.
- When you see `Running on http://127.0.0.1:5000`, open that address in your browser (or `Ctrl + Click` the link).
- Log in with one of the [sample accounts](#sample-accounts).
- Press `Ctrl + C` in the terminal to stop the app.

> [!WARNING]
> Keep this terminal open while you use the app. To run other commands meanwhile, open a second terminal with the **+** button.

### Next time you open the project

You only need these steps:

```powershell
.\venv\Scripts\Activate.ps1
flask --app app run --debug
```

---

## Part 2B – Run with PowerShell Only

Complete [Part 1](#part-1--install-the-required-software-windows) first (VS Code is not needed).

### Step 1. Open PowerShell in the project folder

**Option 1 (easiest):** Open the project folder in File Explorer (the one that directly contains `app.py`). Click the address bar, type `powershell`, and press Enter.

**Option 2:** Open PowerShell from the Start menu and move to the folder:

```powershell
cd "C:\Users\<you>\Documents\LockerLog"
```

Replace the path with where your project folder is. Check that you are in the right place:

```powershell
ls
```

You should see `app.py`, `schema.sql`, `seed.py`, and `requirements.txt` in the list.

### Step 2. Create and activate a virtual environment

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

The line should now start with `(venv)`. If PowerShell says *"running scripts is disabled on this system"*, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

### Step 3. Install the dependencies

```powershell
pip install -r requirements.txt
```

### Step 4. Create the database

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p -e "source schema.sql"
```

Enter your MySQL root password when asked. Nothing appears while you type. That is normal.

### Step 5. Load the starting data

```powershell
python seed.py
```

Enter your MySQL password when asked. It should print `Seeded.`

### Step 6. Start the application

```powershell
flask --app app run --debug
```

Open **http://127.0.0.1:5000** in your browser. Keep the PowerShell window open while you use the app. Press `Ctrl + C` to stop it.

### Next time

Open PowerShell in the project folder, then run:

```powershell
.\venv\Scripts\Activate.ps1
flask --app app run --debug
```

---

## Part 2C – Run in GitHub Codespaces

Codespaces gives you VS Code in your browser, running on a GitHub cloud computer. You do **not** install Python or VS Code on your own computer. You **do** install MySQL inside the Codespace (Step 5), because it is not included.

> [!IMPORTANT]
> The Codespaces terminal is **bash (Linux)**, not PowerShell. Use the commands in this section exactly as written. The Windows paths from the other setups do not apply here.

### Step 1. Create a GitHub account

Go to https://github.com and sign up (free). Skip this step if you already have an account.

### Step 2. Put the project on GitHub

Skip this step if the project is already in a GitHub repository.

1. Click the **+** at the top right of GitHub → **New repository**.
2. Name it `LockerLog`, choose **Private** (recommended), and click **Create repository**.
3. On the new repository page, click **uploading an existing file**.
4. Open your extracted project folder on your computer, select **everything inside it** (`app.py`, `services`, `templates`, and so on), and drag it into the browser window. Do not drag the ZIP file or the outer folder.
5. Wait for the upload to finish, then click **Commit changes**.
6. Check that `app.py` is shown at the top level of the repository, not inside another folder.

### Step 3. Create the Codespace

1. Open your repository on GitHub.
2. Click the green **<> Code** button.
3. Open the **Codespaces** tab.
4. Click **Create codespace on main**.
5. Wait one to two minutes. A VS Code editor opens in your browser with your project files on the left.

### Step 4. Open the terminal and check Python

1. Press `` Ctrl + ` `` (or **Terminal → New Terminal**).
2. Run:

   ```bash
   python --version
   ```

   You should see Python 3.10 or newer.

### Step 5. Install and start MySQL

```bash
sudo apt-get update
sudo apt-get install -y mysql-server
sudo service mysql start
```

- The install takes a few minutes. If a purple/blue screen asks for options, press Enter to accept the defaults.
- A warning such as `su: warning: cannot change directory to /nonexistent` is harmless.
- Check that MySQL is running:

  ```bash
  sudo service mysql status
  ```

  It should say `active` or `running`.

### Step 6. Let the app log in as `root` with no password

On Linux, MySQL's `root` user uses a different login method by default. Change it so the app can connect:

```bash
sudo mysql -e "ALTER USER 'root'@'localhost' IDENTIFIED WITH mysql_native_password BY ''; FLUSH PRIVILEGES;"
```

No output means success. Test it:

```bash
mysql -u root -e "SELECT VERSION();"
```

It should print a version number (8.0.x).

### Step 7. Install the dependencies

```bash
pip install -r requirements.txt
```

### Step 8. Create the database

```bash
mysql -u root < schema.sql
```

No output means success.

### Step 9. Load the starting data

```bash
python seed.py
```

It should print `Seeded.`

### Step 10. Start the application

```bash
flask --app app run --debug
```

### Step 11. Open the app in your browser

1. When the app starts, a popup says **"Your application running on port 5000 is available"**. Click **Open in Browser**.
2. If you missed the popup, open the **PORTS** tab beside the terminal, find port `5000`, and click the **globe icon** under *Forwarded Address*.
3. Log in with one of the [sample accounts](#sample-accounts).
4. Keep the terminal running while you use the app. Press `Ctrl + C` to stop it.

### Using the Codespace again later

Codespaces stop automatically after about 30 minutes of no activity. Your files and database are kept, but MySQL does not start by itself. Each time you come back:

1. Go to https://github.com/codespaces and click your Codespace to open it.
2. In the terminal, run:

   ```bash
   sudo service mysql start
   flask --app app run --debug
   ```

When you are done, stop the Codespace to save your free monthly hours: open https://github.com/codespaces, click the **…** beside your Codespace, and choose **Stop codespace**. **Deleting** the Codespace also deletes its database, so repeat Steps 5 to 9 on a new one.

---

## Sample Accounts

| Role | School ID | Password |
|---|---|---|
| Administrator | `ADM-0001` | `Admin#12345` |
| Student | `2025-2-00001` | `Student#123` |
| Professor/Staff | `EMP-0001` | `Prof#12345` |
| Maintenance | `MNT-0001` | `Maint#12345` |

---

## Quick Demo

1. Log in as the **Student**. The campus map opens: click a building (JPL, COECSA or Sotero), then click a green locker and submit a request.
2. Log out and log in as the **Administrator**.
3. Open **Requests** and approve the request.
4. Open the **Activity Log** to see the recorded actions.

---

## Using a MySQL Password

**Windows (Setups A and B):** MySQL Installer asks you to set a root password, so use `-p` in the database step and type the password when asked. The app and `seed.py` ask for the password once each time they start. If you typed it wrong, they ask again (up to 4 tries).

To skip the prompt for the rest of a PowerShell session, set it first:

```powershell
$env:DB_PASSWORD = 'your-password'
```

This lasts only for that terminal window.

**If your MySQL has no password:** remove `-p` from the database command. The app and `seed.py` will not ask for anything.

**Codespaces (Setup C):** the guide above sets an empty password, so nothing is asked. If you prefer a password, use `BY 'your-password'` in Step 6, add `-p` to the `mysql` commands, and run `export DB_PASSWORD='your-password'` in each new terminal.

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `Access denied for user 'root'` | Wrong MySQL password. Restart the app and type it again at the prompt. See [Using a MySQL Password](#using-a-mysql-password). |
| `Can't connect to MySQL server` (Windows) | MySQL is not running. Press the Windows key, type `services`, open **Services**, find `MySQL80` (or similar), right-click it, and choose **Start**. |
| `Can't connect to local MySQL server through socket` or `Can't connect to MySQL server` (Codespaces) | MySQL is not running. Run `sudo service mysql start`. |
| `Unknown database 'lockerlog'` | The database step was skipped. Repeat the *Create the database* step. |
| `ERROR 1050 … Table 'users' already exists` | The database was already created. Skip that step. To start over, run `mysql -u root -p -e "DROP DATABASE lockerlog;"` (use the full `mysql.exe` path on Windows), then repeat the database step and `python seed.py`. |
| `ModuleNotFoundError` | Dependencies are missing or the virtual environment is not active. Activate it (the line should start with `(venv)`), then run `pip install -r requirements.txt`. |
| `ImportError: cannot import name 'campus' from 'services'` or `TemplateNotFound: campus.html` | `services/campus.py` and the `campus.html` and `campus_building.html` templates are missing from your copy. Make sure they are in the project (and committed to GitHub for Codespaces), then run the app again. |
| `flask` is not recognized | Activate the virtual environment first, or run `python -m flask --app app run --debug` instead. |
| `running scripts is disabled on this system` | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, then activate the environment again. |
| `mysql.exe` path not found | Check the real folder name with `ls "C:\Program Files\MySQL"` and use it in the command (for example `MySQL Server 8.4`). |
| `python` is not recognized | Reinstall Python and tick **Add python.exe to PATH**, then close and reopen PowerShell or VS Code. |
| `Address already in use` / port 5000 busy | Another copy of the app is running. Close the other terminal, or run `flask --app app run --debug --port 5001` and open `http://127.0.0.1:5001`. |
| Terminal is not in the project folder | In VS Code, use **File → Open Folder** and select the folder that directly contains `app.py`. In PowerShell, use `cd` to that folder. |
| Page appears unstyled | Check your internet connection. Tailwind CSS is loaded from a CDN. |
| Invalid login with the correct password | The seed did not run. Repeat the *Load the starting data* step. |
| Codespaces: no popup for port 5000 | Open the **PORTS** tab and click the globe icon beside port `5000`. |

---

## Project Structure

| Path | Purpose |
|---|---|
| `app.py` | Flask routes and role checks |
| `models.py` | User classes: Student, ProfessorStaff, Maintenance, Administrator |
| `services/rentals.py` | Request, approval, cancellation, release, expiry, and maintenance logic (database transactions) |
| `services/fees.py` | Daily rate and fee computation |
| `services/campus.py` | Campus map and building data |
| `db.py`, `config.py` | Database connection and settings |
| `schema.sql` | Database tables and constraints |
| `seed.py` | Starting data (lockers, semesters, sample accounts) |
| `templates/` | HTML pages (Jinja2 with Tailwind classes) |
| `static/` | Custom CSS and JavaScript |
| `docs/` | Proposal, code guide, and activity diagram |

---

## Notes and Assumptions

- The semester dates in `seed.py` are placeholders. Replace them with the real academic calendar.
- The rental fee is ₱5.00 per day, counted from the approval date until the end of the semester. Fees are non-refundable, and each assignment covers one semester.
- Tailwind CSS is loaded through the Play CDN, which is intended for development. For production, build a static CSS file with the Tailwind CLI.
- The sample accounts and the empty database password (Codespaces) are for local development only. Do not use them in a deployed environment.

---

<div align="center">
<sub>LockerLog · Flask + MySQL · October 2026</sub>
</div>
