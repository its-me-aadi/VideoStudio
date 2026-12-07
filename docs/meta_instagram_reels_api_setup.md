# Meta API Setup — Instagram Reels Publishing

> **Scope correction:** The work documented here was for publishing Instagram Reels through Meta's Graph API. It was **not** a Facebook Marketplace API integration. The project takes a local MP4 and publishes it to an Instagram professional account as a Reel.

## 1. What we built

A local Python workflow that:

1. Reads a local `.mp4` file.
2. Creates an Instagram media container configured as a Reel.
3. Uploads the video to Meta's resumable upload endpoint.
4. Checks the container's processing status.
5. Publishes the processed media to Instagram.

The project was developed locally in the `VideoCreationProject` repository. The Instagram upload logic lives in `studio/instagram.py`.

## 2. Meta app and Instagram account setup

The setup sequence we followed was:

1. Open **Meta for Developers** and create a Meta app.
2. Add the Instagram product/use case needed for Instagram content publishing.
3. Add the Instagram account as an **Instagram Tester** where the app's role/testing setup requires it.
4. Open Instagram and accept the tester invitation.
5. In the Meta app, open the Instagram API setup area (the exact menu wording can vary by app dashboard version).
6. Generate an access token for the connected Instagram account.

The dashboard flow we used was under the Instagram use case, around **Manage messaging & content on Instagram → Customize → API setup**.

### Important: match permissions to the login flow

The permission names depend on which Meta login/API setup is selected. Do not blindly combine both sets.

- **Instagram Login flow:** `instagram_business_basic`, `instagram_business_content_publish`
- **Facebook Login / Unified Login flow:** `instagram_basic`, `instagram_content_publish`, together with the required Facebook Page permissions for the selected setup.

Use the permissions shown by the actual app setup flow and ensure the token was generated for the same flow. A token generated for one host/login flow may not work against the other host.

## 3. Token and account ID

The access token is generated in the Meta developer dashboard's Instagram API setup. The Instagram account ID is the ID of the Instagram professional account connected to the app/Page flow; it is not the Meta app ID and not the Facebook Page ID.

We tested the token against the Graph API `/me` endpoint. During troubleshooting, the host and token type needed to match:

- `graph.instagram.com` is used with the relevant Instagram Login flow.
- `graph.facebook.com` is used with the Facebook Login / Unified Login flow.

For the Facebook Login / Unified Login setup used in the working upload path, we switched to:

```text
IG_GRAPH_HOST=graph.facebook.com
```

We also configured the Instagram account ID explicitly rather than relying on automatic discovery.

### Token handling

- Keep the access token private.
- Do not commit `.env` files or paste tokens into source control, logs, screenshots, or chat.
- Do not add `Bearer ` or `OAuth ` to the token value stored in the environment variable; store the raw token string.
- If a token stops working, check expiry, permissions, app/account roles, login flow, and Graph API host before generating another one.

## 4. Environment configuration

The initial single-account configuration used variables like:

```dotenv
IG_ACCESS_TOKEN=YOUR_ACCESS_TOKEN
IG_USER_ID=YOUR_INSTAGRAM_USER_ID
IG_GRAPH_HOST=graph.facebook.com
IG_API_VERSION=v27.0
```

We later changed the configuration approach to support multiple Instagram channels/accounts. The channel-specific naming convention is:

```dotenv
IG_ACCESS_TOKEN_MYTHOLOGY=YOUR_MYTHOLOGY_ACCOUNT_TOKEN
IG_USER_ID_MYTHOLOGY=YOUR_MYTHOLOGY_INSTAGRAM_USER_ID

# Add other channels using the same suffix convention:
# IG_ACCESS_TOKEN_<CHANNEL>=...
# IG_USER_ID_<CHANNEL>=...
```

The channel name is used to select the matching token and Instagram user ID. Keep secrets in `.env`; keep only variable names and usage instructions in documentation or example files.

> The API version should match the version configured by the current implementation and supported by the app. The upload endpoint observed in the successful test used `v27.0`; older setup notes also discussed `v25.0` during initial configuration.

## 5. Verify the token before uploading

Before testing a video upload, make a simple Graph API request using the configured host and token:

```http
GET https://graph.facebook.com/v27.0/me?access_token=<ACCESS_TOKEN>
```

Use the host and endpoint appropriate to the token's login flow. A successful response confirms that the token can be parsed and accepted by that Graph API host; it does not by itself prove that the token has all permissions needed to publish Reels.

Also verify that the configured `IG_USER_ID` is the Instagram professional account ID expected by the publishing endpoints.

## 6. Reel publishing flow in `studio/instagram.py`

The upload implementation follows Meta's resumable Reel publishing sequence:

### Step 1 — Create a Reel media container

Call the Instagram user's `/media` edge with the Reel configuration, including:

- `media_type=REELS`
- The video upload configuration required by the selected API flow
- The required caption and other supported publishing fields

The response returns a container/creation ID.

### Step 2 — Upload the MP4

Upload the video bytes to Meta's resumable upload endpoint. The successful upload path used:

```text
https://rupload.facebook.com/ig-api-upload/v27.0/<CONTAINER_ID>
```

The upload request must use the headers and upload protocol required by Meta's resumable upload API. Do not treat the container creation response as proof that the video bytes have been uploaded.

### Step 3 — Poll processing status

Check the media container's status until Meta reports that processing has completed (for example, `FINISHED`). Handle failure states and timeouts rather than publishing immediately after the upload request.

### Step 4 — Publish the Reel

Once processing is complete, call the Instagram user's `/media_publish` edge with the container ID. The response returns the published media ID when successful.

## 7. Running the uploader

The uploader is a Python module in the local project. The command pattern used was:

```powershell
python -m studio.instagram videos\mythology\icarus.mp4 --caption "Your Reel caption"
```

Use the channel-selection arguments supported by the current `studio/instagram.py` implementation when publishing to a specific account. The later multi-account implementation reads channel-specific environment variables such as `IG_ACCESS_TOKEN_MYTHOLOGY` and `IG_USER_ID_MYTHOLOGY`.

## 8. Troubleshooting notes from our setup

### OAuth error 190 — “Cannot parse access token”

This occurred during the initial host/token troubleshooting.

Checks:

1. Confirm the token is the raw token, without a `Bearer ` or `OAuth ` prefix.
2. Confirm that the token was generated for the selected login flow.
3. Match the Graph API host to that flow (`graph.instagram.com` versus `graph.facebook.com`).
4. Confirm that the token has the publishing permissions required by that flow.
5. Confirm that the configured Instagram account ID belongs to the connected professional account.

Changing the host is not a universal fix; it must match the token's login flow.

### Container created, but upload/publish fails

Check each stage independently:

- Container creation response and container ID
- Video upload HTTP response
- Processing status and any reported error
- Publish response

A successful container-creation call does not mean the Reel is published.

### Video processing failures

We observed that a test MP4 could upload successfully at the HTTP layer but still fail during Instagram processing. Validate the actual media file, not just the upload response. In particular, check that the MP4 uses a compatible video/audio encoding, dimensions, frame rate, duration, and file size according to Meta's current Reel publishing requirements.

## 9. What was successfully verified

- The Instagram upload flow was made to work with the `graph.facebook.com` host and the Facebook-hosted resumable upload endpoint.
- A local MP4 Reel upload completed successfully in a test.
- The implementation was subsequently adjusted to support multiple Instagram accounts using channel-suffixed environment variables.

Some earlier troubleshooting values and permission names were specific to the selected login flow. Re-check the Meta dashboard and current Meta documentation if the app, account, or login configuration changes.

## 10. Security and maintenance checklist

- [ ] `.env` is excluded from Git.
- [ ] Tokens are never printed in logs.
- [ ] Each channel has its own access token and Instagram account ID.
- [ ] The selected Graph API host matches the token's login flow.
- [ ] The token has the required publishing permissions.
- [ ] The configured API version is supported.
- [ ] The uploader checks processing status before publishing.
- [ ] Upload and publish errors are surfaced with useful, non-secret diagnostics.
- [ ] Token renewal/expiry is monitored.

## 11. Official references

- Meta for Developers: https://developers.facebook.com/
- Instagram Platform documentation: https://developers.facebook.com/docs/instagram-platform/
- Instagram API with Facebook Login: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-facebook-login/
- Instagram API with Instagram Login: https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/

---

**Reminder:** This document describes the Instagram Reels publishing integration through Meta's APIs. It does not describe listing, searching, or managing items on Facebook Marketplace.
