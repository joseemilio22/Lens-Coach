# LensCoach (Streamlit frontend, demo mode)

A frontend-only demo of LensCoach with two new features: an AI-style photo editor and a "What if?" coach chat.
It needs **no API key** and has **no AI cost**. Everything runs in Demo mode.

## Run it on your computer
```bash
pip install -r requirements.txt
streamlit run app.py
```
Then open http://localhost:8501

## Put it online for free (Streamlit Community Cloud)
1. Create a GitHub repository and upload these files, keeping the same structure:
   - `app.py`
   - `requirements.txt`
   - `.streamlit/config.toml`
   - `README.md`
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **New app**, choose your repository and branch, and set **Main file path** to `app.py`.
4. Click **Deploy**. You get a public link you can paste in your presentation.

## Where a real AI would connect later
Search for `BACKEND HOOK` in `app.py`. There are three places: creating the shot plan, the photo editor, and the coach replies.
Never put an API key in the code. In Streamlit Cloud, store it in **Settings > Secrets**.
