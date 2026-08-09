# Charming Tavern — host it anywhere

One process = one tavern = one shared evening (all visitors share the
traveler; that is the chatroom design). No database, no build step.

## The only secret
Set `XAI_API_KEY` as an environment variable on your host and Grok
voices the room automatically. Leave it unset for deterministic
template voices. The key never reaches the browser; every model
failure falls back silently to templates.

## Railway / Render (easiest)
1. Push this folder to a GitHub repo.
2. New project -> deploy from repo (both detect the Dockerfile).
3. Add env var: XAI_API_KEY = <your key>. Optional: SEED, XAI_MODEL.
4. Open the URL. The AOL window and TSR map are the whole client.

## Fly.io
    fly launch --no-deploy    # accepts Dockerfile
    fly secrets set XAI_API_KEY=<your key>
    fly deploy

## Any VPS / your own box
    HOST=0.0.0.0 PORT=80 XAI_API_KEY=<key> python3 app.py
(python3.10+ only; stdlib http.server; put nginx/caddy in front for TLS)

## Local, exactly as before
    python3 play_web.py [--stage4 grok]   # binds 127.0.0.1
