# Deploy Mines Research on Render (one free Web Service)

## Before you start
This configuration uses Render's free Web Service. Free services do not include a
persistent disk, so SQLite research history can be lost when the service restarts
or is redeployed. The app itself can still run. If you need durable history, use a
paid persistent disk or a managed external database.

## 1. Put the project on GitHub
Create a new GitHub repository. Extract this ZIP on your PC, open the
`mines-research-unified` folder, and upload the *contents* of that folder to the
repository root. The root must contain `render.yaml`, `requirements.txt`, `app/`,
and `frontend/` (not an extra nested project folder).

## 2. Create the Render service
1. Sign in to Render and connect your GitHub account.
2. Choose **New +** → **Blueprint**.
3. Select the repository you just created.
4. Review the service and choose **Apply**.
5. Wait for the build and deployment to finish.

Render runs the build in its own cloud environment. You do not need to install
Python, Node.js, or build the React app on your PC.

## 3. Open and test
Open the `.onrender.com` URL shown by Render.
Check `/api/health` and `/docs` on the same domain.

## Data use on your PC
The ZIP is only about 35 KB. Uploading it to GitHub uses very little data.
The frontend build and backend installation happen on Render, not your PC.
Avoid running `npm install`, local builds, or repeated ZIP uploads unless needed.
After deployment, ordinary use consumes data like any website; large file uploads
and repeated refreshes use more.

## Important research limitation
The candidate tile algorithms are unverified. This app is a research recorder and
comparison tool, not a reliable future-mine predictor. Do not treat any tile as
confirmed safe.
