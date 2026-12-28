![Arpenteur](assets/logo.svg)

# Arpenteur

[![Test](https://github.com/alp78/arpenteur/actions/workflows/test.yml/badge.svg)](https://github.com/alp78/arpenteur/actions/workflows/test.yml)
[![Licence](https://img.shields.io/badge/licence-Apache_2.0-6E1C1C)](LICENSE)
![Python](https://img.shields.io/python/required-version-toml?tomlFilePath=https%3A%2F%2Fraw.githubusercontent.com%2Falp78%2Farpenteur%2Fmain%2Fpyproject.toml&logo=python&logoColor=white)
![Windows, macOS and Linux](https://img.shields.io/badge/platforms-Windows_%7C_macOS_%7C_Linux-8A6A3A)
![PostgreSQL with PostGIS](https://img.shields.io/badge/PostgreSQL-PostGIS-4169E1?logo=postgresql&logoColor=white)
![Swiss commercial register](https://img.shields.io/badge/source-Swiss_commercial_register-D9A441)

Arpenteur is a prospecting and client management application for the Swiss market, on your own computer. It reads the Swiss commercial register, sorts and ranks the companies it finds against your own criteria, and follows each client from the first meeting to the paid invoice. AI prepares the work. You decide who is contacted and what is sent.

An *arpenteur* is the surveyor who paces out a territory parcel by parcel. This one surveys a market.

- **Free and open source:** the code is published under the [Apache 2.0 licence](LICENSE).
- **Windows, macOS and Linux:** the installation has a section for each system.
- **Data on your machine:** the database is local, and only the text the AI has to read leaves it ([details](#where-your-data-goes)).

![The Arpenteur companies page: fictional companies with their sector, segment, fit score and pipeline state](docs/screenshots/companies.png)

## Intended users

Independents and small companies that sell to other companies in Switzerland. The territory, the sectors and the criteria are settings, so the same tool suits a consultant looking for clients, a recruiter reading hiring signals or an association looking for members.

## How it works

```mermaid
flowchart LR
    A[(Commercial register)] --> B[Sort by activity<br/>AI]
    B --> C[Read the website<br/>AI]
    C --> D[Rank against<br/>your brief<br/>AI]
    D --> E{You decide}
    E -->|Pursue| F[Draft or campaign<br/>approved by you]
    E -->|Leave out| G[Kept with the reason]
    F --> H[Client file, quotes<br/>and QR invoices]
```

1. **Survey**

   Arpenteur lists the companies of the cantons and legal forms you choose, from the federal index of the register (Zefix).

2. **Sorting**

   AI reads the purpose each company registered and places it in your sectors and segments.

3. **Research**

   AI reads the company's own website and notes what it sells, the tools it uses and what argues against contacting it. This step costs about one franc per company when paid by use.

4. **Ranking**

   AI scores each company against the brief you wrote and shows its reasons.

5. **Decision**

   You review the ranking on a board. A message leaves only after you have read and approved it.

6. **Follow-up**

   Meetings, notes, documents, quotes and invoices with the Swiss QR payment part stay in the client's file.

## The console

One local web console holds the whole path, from the survey to the invoice. Its pages are grouped by task: prospecting, outreach, clients, sales and system. Every company and person in these screenshots is fictional.

| | |
|---|---|
| **Companies**, the survey ranked against your brief<br/>![Companies](docs/screenshots/companies.png) | **Company**, the score with its reasons and a draft opening line<br/>![Company](docs/screenshots/company.png) |
| **Board**, each company being worked and its next step<br/>![Board](docs/screenshots/board.png) | **Map**, the establishments by score band on the federal map<br/>![Map](docs/screenshots/map.jpg) |
| **Client**, the projects, the record and the dossier<br/>![Client](docs/screenshots/client.png) | **Programme**, the members of a campaign stage by stage<br/>![Programme](docs/screenshots/programme.png) |
| **Calendar**, meetings and deadlines and nothing else<br/>![Calendar](docs/screenshots/calendar.png) | **Quotes**, each offer with its state and its total<br/>![Quotes](docs/screenshots/quotes.png) |
| **Quote**, the lines of one offer, movable until it is sent<br/>![Quote](docs/screenshots/quote.png) | |

The console follows the light or dark theme of the system, and its pages stay usable on a phone.

<p>
  <img src="docs/screenshots/board-dark.png" alt="The board in the dark theme" width="66%" />
  <img src="docs/screenshots/companies-phone.png" alt="The companies page on a phone" width="22%" />
</p>

## Installation

Allow about half an hour the first time. You will install three things, all free:

- **Docker:** runs the database
- **uv:** installs Python and Arpenteur
- **Claude Code:** gives access to the AI with a paid Claude subscription

An Anthropic API key, billed by use, can replace Claude Code.

Start with the section for your system, then follow the common steps.

### Windows

Arpenteur runs inside Ubuntu, a Linux system that Windows can install for you.

1. Open the Start menu, type `PowerShell`, right-click it and choose **Run as administrator**. Install Ubuntu, then restart the computer:

   ```powershell
   wsl --install
   ```

2. After the restart, Ubuntu opens and asks for a user name and a password of your choice.
3. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it. In its settings, open **Resources**, then **WSL integration**, and turn on **Ubuntu**.
4. In the **Ubuntu** window, install uv, then close the window and open Ubuntu again:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

Type every command below in the Ubuntu window, never in PowerShell.

### macOS

1. Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) and start it once.
2. Open the **Terminal** application and install uv, then open a new Terminal window:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

macOS may offer to install the command line developer tools the first time you use `git`. Accept, wait for the end, then repeat the command.

### Linux

1. Install Docker Engine and its Compose plugin by following [Docker's page for your distribution](https://docs.docker.com/engine/install/).
2. Allow your account to use Docker, then log out and back in:

   ```bash
   sudo usermod -aG docker $USER
   ```

3. Install `git` and `curl` with your package manager, then uv. Open a new terminal afterwards:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

### Common steps

1. **Download Arpenteur**

   uv installs the right Python and every component inside the folder.

   ```bash
   git clone https://github.com/alp78/arpenteur
   cd arpenteur
   uv sync
   ```

2. **Start the database**

   The first start downloads about 400 MB.

   ```bash
   docker compose up -d
   cp .env.example .env
   uv run arpenteur init-db
   ```

   The last line ends with `ready` and the five modules. On a Mac with an Apple chip, Docker mentions a `linux/amd64` platform. The database works all the same.

3. **Connect the AI**

   Install Claude Code, then start it once to sign in through your browser. Type `/exit` to leave it.

   ```bash
   curl -fsSL https://claude.ai/install.sh | bash
   claude
   ```

   To pay by use instead, put an API key in the file `.env` as `ANTHROPIC_API_KEY`, then choose the key in the console under **Settings**, **Model access**.

4. **Request access to the register**

   Access is free. Write to zefix@bj.admin.ch with your name and what you survey. When the credentials arrive, put them in `.env` as `ZEFIX_USER` and `ZEFIX_PASSWORD`. You can explore and configure the application while you wait.

5. **Open the console**

   ```bash
   uv run arpenteur console
   ```

   Open <http://127.0.0.1:8000> in your browser. The home page lists what is still missing, each item with a link to its setting. Press Ctrl+C in the terminal to stop.

### Your first ranked list

1. Under **Settings**, tick your cantons and legal forms, then write your scoring brief from the example provided.
2. On **Operations**, press **Sweep the register**, then **Fetch company detail** with a size of 250.
3. Press **Sort into segments**, then **Score against the brief** with "only companies with website research" unticked.
4. Open **Companies** and sort by fit.

[The setup page](docs/setup.md) explains every setting, and [the manual](docs/index.md) has a guide for each page. The manual also opens inside the console, under **Help**.

### Problems during installation

- **`uv: command not found`:** open a new terminal window.
- **`Cannot connect to the Docker daemon`:** start Docker Desktop and wait until it reports that it is running.
- **`cannot connect to PostgreSQL`:** run `docker compose up -d` in the `arpenteur` folder.
- **Anything else:** `uv run arpenteur doctor --quick` names each missing piece and where to set it.

### Update and removal

```bash
git pull
uv sync
uv run arpenteur init-db
```

To remove Arpenteur, run `docker compose down -v` in its folder, then delete the folder. This erases the database, so [export it first](docs/operations.md) if you want to keep your data.

## Where your data goes

**The database**

- It runs on your machine and accepts connections from it alone.
- The console has no password for the same reason, so never open it to a network.

**The AI provider**

- It receives the text it has to read: registered purposes, company files and, if you use those features, client documents.
- Read the provider's terms before you submit confidential documents.

**The federal address search**

- It receives the addresses to place on the map.

Prospecting involves personal data and unsolicited e-mail, which Swiss law regulates. Read [the legal page](docs/legal.md) before your first campaign.

## For developers

Arpenteur is a Python application with PostgreSQL and PostGIS, a FastAPI console and about 1,790 automated tests. Its five modules each own one database schema and their own migrations:

- **scout:** the survey, the officers, the scoring and the drafts
- **geo:** the establishments and the map
- **clients:** clients, projects, notes, mail, lists and campaigns
- **sales:** rate cards, quotes, invoices and time entries
- **analytics:** read-only views over the other four

Dependencies point one way, from sales to clients to scout, and a test keeps it so. A module turned off in `arpenteur.toml` has no pages and no tables.

```bash
uv run pytest
```

The tests need the database container and no account: the register, the AI and the web are replaced by recorded or simulated answers. Without the container, the tests that need the database are skipped. [The design pages](docs/index.md) give the reasons behind each choice, and [the command reference](docs/cli.md) lists every command.

## Licence and author

Arpenteur is published under the [Apache 2.0 licence](LICENSE). You may use, change and redistribute it, companies included, as long as you keep the copyright notice and the [NOTICE](NOTICE) file. The software comes without warranty.

Designed and developed by [PERINGER](https://peringer.ch), IT services in French-speaking Switzerland: data platforms, AI and custom software.
