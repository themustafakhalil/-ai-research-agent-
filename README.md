# AI Research Agent

Type a topic and get a research report with sources.

**Tools:** CrewAI (single agent), Groq `openai/gpt-oss-120b`, DuckDuckGo search (`ddgs`), Streamlit.

## Files

```
ai-research-agent/
├── app.py                        # web page
├── research_agent.py             # agent and search tool
├── requirements.txt              # libraries
├── README.md
├── .gitignore
└── .streamlit/
    └── secrets.toml.example      # shows how the key is written
```

## Deploy on Streamlit Community Cloud

1. Get a free API key at https://console.groq.com/keys
2. Upload these files to a GitHub repository.
3. Go to https://share.streamlit.io and click **Create app**.
4. Choose your repository, branch `main`, main file `app.py`.
5. In **Advanced settings**, pick Python **3.12** and add to Secrets:

```toml
GROQ_API_KEY = "your-key"
```

6. Click **Deploy**.
