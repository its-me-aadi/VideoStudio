# YouTube API setup (end to end)

How YouTube upload was set up for this project, and how to add more channels.

**Two parts:**

1. **Google Cloud, one time.** One project and one `client_secret.json`. All channels share it.
2. **Per channel.** Each account logs in once. Its login is saved in `secrets\<account_id>\youtube_token.json`.

```
VideoCreationProject\
├── client_secret.json                      ← Part A. Shared by all accounts.
└── secrets\
    ├── myth_lantern\youtube_token.json     ← Part B. One per account.
    └── roblox_tales\youtube_token.json
```

Google changes menu names now and then. If a name below is different, look for the closest one.

---

## Part A. Google Cloud (one time)

### 1. Create a project
1. Open <https://console.cloud.google.com> and sign in with a Google account.
2. Click the project picker at the top, then **New project**.
3. Name it `VideoCreationProject` and click **Create**.
4. Select the new project in the picker. Check the name at the top before every next step.

### 2. Turn on the YouTube Data API
1. Menu → **APIs & Services** → **Library**.
2. Search **YouTube Data API v3**.
3. Open it and click **Enable**.

### 3. Set up the consent screen
Menu → **APIs & Services** → **OAuth consent screen** (also called **Google Auth Platform**).

1. Click **Get started**.
2. App name: `VideoCreationProject`. Support email: your email.
3. Audience: **External**.
4. Contact email: your email. Accept the policy and click **Create**.

### 4. Add the upload permission
1. Open **Data access** → **Add or remove scopes**.
2. Add this one scope and save:
   ```
   https://www.googleapis.com/auth/youtube.upload
   ```
   Upload only. The project cannot read or delete anything on the channel.

### 5. Publish the app to production
1. Open **Audience**.
2. Click **Publish app** and confirm.

Why: an app left in **Testing** makes logins expire after 7 days. Uploads would stop every week. In production the login stays valid.

Google will show an "unverified app" warning at login. That is normal for your own app. You do not need to submit it for verification.

### 6. Create the OAuth client
1. Open **Clients** (or **APIs & Services** → **Credentials** → **Create credentials** → **OAuth client ID**).
2. Application type: **Desktop app**.
3. Name: `VideoCreationProject Desktop`. Click **Create**.
4. Click **Download JSON**.

### 7. Put the file in the project
Rename the download to `client_secret.json` and put it in the project root:

```powershell
Move-Item "$HOME\Downloads\client_secret_*.json" C:\Users\itsad\Desktop\VideoCreationProject\client_secret.json
```

Check that the file starts with `"installed"`. That means it is a Desktop client, which the code needs.

`client_secret.json` is in `.gitignore`. Never commit it, never paste it in a chat.

---

## Part B. Connect one channel (do this for each account)

### 1. Have the channel ready
The YouTube channel must already exist. For a new channel: YouTube → profile picture → **Create a channel**. Set the name, logo and banner.

### 2. Have a video and a story ready
A first upload needs a finished video. Make a private test:

```powershell
python run.py generate roblox_tales haunted_house
```

### 3. Upload privately once to log in
```powershell
python run.py upload roblox_tales haunted_house --platform youtube --privacy private
```

A browser opens:

1. Choose the Google account that owns the channel.
2. If the account has several channels, **pick the one for this account**. The code cannot check which one you picked.
3. You see "Google hasn't verified this app". Click **Advanced** → **Go to VideoCreationProject (unsafe)**. This is your own app.
4. Click **Continue** to allow uploading.
5. The page says the flow finished. Go back to PowerShell.

The login is now saved here, and the video uploads:

```
secrets\roblox_tales\youtube_token.json
```

### 4. Check it
1. Open YouTube Studio → **Content**.
2. The test video must be on the **right channel**, set to private.
3. Run `python -m studio.accounts`. The channel must show `youtube: ok`.

Wrong channel? Delete `secrets\roblox_tales\youtube_token.json` and do step 3 again.

From now on the token refreshes by itself. No browser again.

---

## Part C. What each account controls

In `accounts\<account_id>.json`:

```json
"youtube": { "enabled": true, "privacy": "public", "category": "entertainment" }
```

- `privacy`: `public`, `unlisted` or `private`. Default is `private` if left out.
- `category`: a name like `entertainment` or `gaming`, or a number.
- Override once with `--privacy private` on the command.
- Title, description and tags come from the story file. The account's hashtags and tags are added when missing.

---

## Add a new channel: checklist

1. Create the channel on YouTube.
2. Add `accounts\<new_id>.json`.
3. Run a private test upload (Part B step 3). Pick the right channel in the browser.
4. Check it in Studio.
5. Set `"privacy": "public"` in the account file when ready.

No code change. Part A is not repeated.

---

## Problems

| What you see | Cause | Fix |
|---|---|---|
| `Google app file not found` | `client_secret.json` missing | Do Part A step 7 |
| Browser says "Access blocked" or "not verified" | App not published, or wrong Google account | Publish the app (A5). Or add your account as a test user |
| `invalid_grant`, or login stops working | Login expired or was revoked. A Testing-mode app expires every 7 days | Publish to production. Delete `secrets\<id>\youtube_token.json`. Upload once to log in again |
| `accessNotConfigured` or "API not enabled" | YouTube Data API is off, or on a different project | Enable it in the same project as the client (A2) |
| `quotaExceeded` | Daily limit used | Wait for the next day. Google resets at midnight Pacific. Check the **Quotas** page |
| Video went to the wrong channel | Wrong channel picked in the browser | Delete that account's token. Log in again and pick the right channel. Delete the video in Studio |
| Video is private but the account says public | Check the Studio visibility. Check `--privacy` on the command | Fix the account file or the command. Edit the video in Studio |
| Not showing as a Short | Needs vertical video, 3 minutes or less | The code adds `#Shorts` to the description |
| Retry after a failure | Run the same command again | Only the failed platform is tried. The video is not made again |

---

## Safety

- Never commit or share `client_secret.json` or any `youtube_token.json`.
- `secrets\` and `client_secret.json` are in `.gitignore`.
- To cut off a login: <https://myaccount.google.com/permissions> → remove the app. Then delete the token file.
- If `client_secret.json` leaks: Google Cloud → **Clients** → reset the secret or make a new client. Download the new file. Old logins stop working, so log in again.
