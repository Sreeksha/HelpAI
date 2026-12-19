# HelpAI

HelpAI turns any website into a chatbot. Give it a URL and it scrapes the site, builds a vector index of the content, and answers visitors' questions with Retrieval-Augmented Generation (RAG). The chatbot can be embedded on any page with a single script tag.

## How it works

1. **Scrape:** the Flask server crawls the given website (BeautifulSoup) and collects page text.
2. **Index:** text is split into chunks (`RecursiveCharacterTextSplitter`), embedded with HuggingFace `all-MiniLM-L12-v2`, and stored in a FAISS vector store.
3. **Answer:** for each question, the top matching chunks are retrieved and passed as context to Google Gemini, which writes a grounded answer.
4. **Deploy:** the dashboard (React + Firebase Auth/Realtime Database) lets users create chatbots and gives them an embeddable widget.

## Project structure

```
HelpAI/
├── server/   Flask API: scraping, indexing, question answering (LangChain, FAISS, Gemini)
├── site/     React dashboard: sign up / login, create and manage chatbots (Firebase)
└── widget/   Embeddable chatbot (chatbot.js + chatbot.css, jQuery)
```

## Running locally

### 1. Server

```bash
cd server
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # then add your GOOGLE_API_KEY
python app.py                 # runs on http://127.0.0.1:5000
```

API endpoints:

| Endpoint | Method | Purpose |
|---|---|---|
| `/init?url=<site>` | GET | Scrape a website into `scrapedData.txt` |
| `/create` | GET | Build the FAISS index from the scraped text |
| `/ask` | POST `{"query": "..."}` | Answer a question |
| `/chat?query=...` | GET | Same as `/ask`, via query string |

### 2. Dashboard

```bash
cd site
npm install
cp .env.example .env          # then fill in your Firebase web config and API URL
npm start                     # runs on http://localhost:3000
```

### 3. Embedding the widget

```html
<script src="https://ajax.googleapis.com/ajax/libs/jquery/2.0.3/jquery.min.js"></script>
<script>window.HELPAI_API_URL = "https://your-server.example.com/ask";</script>
<script src="https://cdn.jsdelivr.net/gh/YOUR_GITHUB_USERNAME/HelpAI/widget/chatbot.js"></script>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/YOUR_GITHUB_USERNAME/HelpAI/widget/chatbot.css">

<mybot></mybot>
```

## Tech stack

Python, Flask, LangChain, FAISS, HuggingFace sentence-transformers, Google Gemini, BeautifulSoup · React, React Router, Firebase · jQuery

## Team

Built as a team project. <!-- Add your teammates' names and GitHub profiles here -->
