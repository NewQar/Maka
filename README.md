# MAKA

The MAKA shop, 3D fitting room, and admin, in one small Node.js app.

- **Shop:** `/`. It reads every piece and label from the database.
- **Admin:** `/admin`. Sign in to add and edit pieces, labels and people.
- **Database:** one SQLite file. It holds accounts, pieces, labels, and every uploaded photo and graphic.

## Run it on your computer

You need Node.js 22.13 or newer (check with `node -v`).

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

## Deploying

The app is a normal Node server with one database file. The host has to keep that file between restarts, so pick one with a persistent disk or volume:

- **Railway:** new project from your GitHub repo. Add a Volume mounted at `/data`.
- **Render:** Web Service from your repo. Add a Disk mounted at `/data`. The free tier has no disk.
- **Fly.io:** `fly launch`, then `fly volumes create data`, and mount it at `/data`.

Set these environment variables on the host:

```
DATABASE_PATH=/data/maka.db
ADMIN_EMAIL=you@example.com
ADMIN_PASSWORD=a-long-password      # remove after the first start
NODE_VERSION=22                      # some hosts need this
```

Use these commands:

- **Build:** `npm install`
- **Start:** `npm start`

The host sets `PORT` automatically.

**Backups:** download the `/data/maka.db` file now and then. It's the whole shop, images included.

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
  admin.html/js   the admin
  three/          three.js library files
```

## Notes

- Passwords are hashed with scrypt. Sign-in uses an httpOnly cookie that lasts 14 days. Changes require a custom header, which blocks cross-site requests. After 10 failed sign-ins from one address, sign-in is locked for 15 minutes.
- Checkout isn't connected. That's the next step: for example Billplz, ToyyibPay or Stripe for FPX payments.
- The real labels listed (The Cap City, SVG Worldwide, Pestle & Mortar Clothing, Futuremade Studio, Nerdunit) are there to show how listings look. Get their permission before going public, or remove them in admin.
