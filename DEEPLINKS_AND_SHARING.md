# Deep links & sharing (Play Console + rich previews)

## 1. Google Play Console — Web links

Use **one path per type** (Prefix). Domain: `suqsphere.com`, scheme: `https`.

### Paths to **keep** (already correct)
- `/post/` — single post (use this; backend serves `/post/<id>` with rich OG)
- `/post_content/` — legacy post URL (optional; can remove if app only uses `/post/`)
- `/product/` — product detail
- `/reel/` — single reel
- `/reels/` — same as reel (both supported)

### Paths to **add**
- **`/profile/`** — user profile (e.g. `https://suqsphere.com/profile/5/`)
- **`/gig/`** — single gig (e.g. `https://suqsphere.com/gig/3`)
- **`/gigs/`** — same as gig (e.g. `https://suqsphere.com/gigs/3/`)

### Path you can **remove** (optional)
- **`/post_content/`** — only if the app always shares and opens `/post/<id>` and you no longer need the old path.

---

## 2. Share URLs (use these in the app)

When the user shares from the app, use these base URLs so that (1) the link opens the app when installed, and (2) when not installed, the user can go to the store. The backend serves the same paths with **rich Open Graph** so Facebook/WhatsApp show a thumbnail, title, and description.

| Content   | URL format (HTTPS) |
|----------|---------------------|
| Post     | `https://suqsphere.com/post/<post_id>` |
| Product  | `https://suqsphere.com/product/<product_id>` |
| Reel     | `https://suqsphere.com/reels/<reel_id>/` |
| Profile  | `https://suqsphere.com/profile/<user_id>/` |
| Gig      | `https://suqsphere.com/gig/<gig_id>` or `https://suqsphere.com/gigs/<gig_id>/` |

---

## 3. Rich previews (Facebook / WhatsApp)

The backend serves **Open Graph** and **Twitter Card** meta tags for each of the above URLs:

- **Product:** first product image, title, short description.
- **Gig:** title, description, price (e.g. `NGN 50,000`).
- **Post:** first post image (if any), snippet of post content.
- **Reel:** caption snippet; image is default (reels are video, no thumbnail stored).
- **Profile:** profile picture (or SuqSphere logo), display name, @username.

Crawlers hit the URL and read the meta tags; the preview is shown in the share card. When the user taps the link, Android App Links open the app (or the page offers an “Install” button).

---

## 4. App behaviour to implement

1. **Profile screen**  
   Add a “Share profile” action that shares:  
   `https://suqsphere.com/profile/<current_user_id>/`

2. **Gig detail screen**  
   Add a “Share” button that shares:  
   `https://suqsphere.com/gig/<gig_id>` (or `/gigs/<gig_id>/`).

3. **Services / gig list**  
   On each gig row, add a share button that opens the share sheet with:  
   `https://suqsphere.com/gig/<that_gig_id>`  
   (and optionally deep link to gig detail when the user opens the link in the app).

Use the system share sheet (e.g. `Share.share` in React Native) with the URL as the shared link; no need to pass image separately for the preview, as the backend serves it via OG.
