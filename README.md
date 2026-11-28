# MAKA

The MAKA shop, 3D fitting room, and admin, in one small Node.js app.

- **Shop:** `/`. It reads every piece and label from the database.
- **Admin:** `/admin`. Sign in to add and edit pieces, labels and people.
- **Database:** SQLite. Online it uses Turso (free); on your computer it's a local file. It holds accounts, pieces, labels, and every uploaded photo and graphic.

## Run it on your computer

You need Node.js 20 or newer (check with `node -v`).

```bash
npm install
ADMIN_EMAIL=you@example.com ADMIN_PASSWORD='a-long-password' npm start
```

Open http://localhost:3000 for the shop and http://localhost:3000/admin to sign in.

On the first start, the server does two things:

1. It loads the starting catalogue from `public/data.js`: 20 pieces and 6 labels.
2. It creates your admin account from `ADMIN_EMAIL` and `ADMIN_PASSWORD`.

After that, you can start it with plain `npm start`. You can also create an admin account any time with:

```bash
npm run create-admin -- you@example.com "a long password" Awi
```

## Adding a piece (admin → Pieces → + Add piece)

| Field | What it does |
|---|---|
| Name, label, category, price | What shoppers see. Old price shows it as a sale. |
| 3D shape | The model the piece uses in the fitting room: T-shirt, long sleeve, hoodie, coach jacket, straight, wide, relaxed or shorts, curved cap, fitted cap, bucket hat. |
| Fabric | The surface texture: jersey, denim, fleece, corduroy and so on. |
| Fit | Slim, Regular, Relaxed or Oversized. Changes how big it looks on the model. |
| Chest width / body length (cm) | Optional. Measure size M laid flat. These override the fit. About 50 cm chest is slim, 56 cm relaxed, and 60 cm or more is boxy. |
| Colours | Each colour can be marked sold out. Sold-out colours can still be tried on. |
| Photos | The first one is the cover on the shop card. Photos are shrunk in the browser before upload, so phone photos are fine. |
| Graphics | Upload artwork (PNG with a transparent background works best). Choose front, back, left or right sleeve, or left or right side, then set the height and width in cm. It appears on the 3D model straight away. |

Saving makes it live in the shop immediately.

## People and roles

- **Admin:** everything, including adding and removing people and deleting labels.
- **Editor:** can add and edit pieces and labels.

To add someone, go to admin → People. Give them a starting password privately. They can change it with the Password button.

## Photo try-on (real photos, AI)

The fitting room has two views:

- **Real photo (AI):** a real photo of a person, dressed in your real product photo by FASHN's try-on AI.
- **3D model:** the free 3D figure.

The Real photo view appears once `FASHN_API_KEY` is set.

**Set it up**
1. Make an account at fashn.ai, buy a few credits, and create an API key. It costs about US$0.075 per new picture.
2. Add `FASHN_API_KEY` to Render's environment variables and redeploy.
3. In **admin → Models**, upload one to three model photos:
   - Full body, standing, facing the camera.
   - Fitted clothes and a plain background.
   - Only photos of people who agreed to it.
4. For each piece, upload a clean product photo: the garment alone, front view, flat or on a hanger. Tap **AI** on it in the editor.

**How it behaves**
- Shoppers pick a model, or upload their own full-body photo, then tap **Make the photo**.
- Pieces set to "Mine" stay as they are in the photo. So shoppers can see a shop shirt with the black pants they're already wearing.
- Their own photo is sent to FASHN to make the picture and is not saved by MAKA.
- Results on MAKA's model photos are saved, so the same outfit never costs twice.
- Tops, jackets and pants work. Hats and shoes stay in 3D.

**Cost limits** (environment variables)
- `TRYON_PER_HOUR`: new pictures per visitor per hour (default 10).
- `TRYON_DAILY_LIMIT`: new pictures per day for the whole shop (default 150, about US$11 at most).

**Test without spending credits:** run locally with `TRYON_MOCK=1`.

## Deploying for free: Render + Turso

The website runs on **Render** (free web service). The database, including all photos and graphics, lives on **Turso** (free). Render's free servers lose any files on restart, so nothing is stored there.

**1. Make the database on Turso**
1. Sign up at turso.tech. Logging in with GitHub works.
2. Create a database named `maka`. Pick the region closest to Malaysia (Singapore, or the nearest one listed).
3. On the database page, copy its **URL** (starts with `libsql://`), then create a **token** and copy that too.

**2. Put the site on Render**
1. Sign up at render.com with GitHub.
2. Click **New → Blueprint**, pick the `Maka` repo, and Render reads `render.yaml` for you. Or use **New → Web Service** and set:
   - Build `npm install`
   - Start `npm start`
   - Instance type **Free**
3. Add these environment variables:
   - `TURSO_DATABASE_URL` = the `libsql://` URL
   - `TURSO_AUTH_TOKEN` = the token
   - `ADMIN_EMAIL` = your email
   - `ADMIN_PASSWORD` = a long password. Remove it after the first start.
   - `FASHN_API_KEY` = optional, turns on photo try-on.
   - `NODE_VERSION` = `22`
4. Deploy. Your link is `https://<name>.onrender.com`, and the admin is at `/admin`.

**Free-tier trade-off:** Render puts a free site to sleep after 15 minutes with no visitors. The next visitor waits about a minute while it wakes up. Upgrading the Render service later removes that, and nothing else changes.

**Other hosts:** the same code runs on Railway, Fly.io or a VPS. Either set the two Turso variables, or leave them out and set `DATABASE_PATH` to a file on a persistent disk.

**Backups:** in Turso's dashboard, or with `turso db shell maka .dump > backup.sql`.

## Files

```
server.js         web server, sign-in, API, image serving
db.js             database tables, passwords, first-run setup
scripts/          create-admin command
public/
  index.html      the shop
  app.js          shop logic, fitting room, bag
  engine.js       the 3D model and clothes (three.js)
  data.js         starting catalogue, partner pages, page text
  (tryon.js at the top level: the AI photo try-on, calls FASHN)
  admin.html/js   the admin
  three/          three.js library files
```

## Notes

- Passwords are hashed with scrypt. Sign-in uses an httpOnly cookie that lasts 14 days. Changes require a custom header, which blocks cross-site requests. After 10 failed sign-ins from one address, sign-in is locked for 15 minutes.
- Checkout isn't connected. That's the next step: for example Billplz, ToyyibPay or Stripe for FPX payments.
- The real labels listed (The Cap City, SVG Worldwide, Pestle & Mortar Clothing, Futuremade Studio, Nerdunit) are there to show how listings look. Get their permission before going public, or remove them in admin.
