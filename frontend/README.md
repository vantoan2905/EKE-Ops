# EKE Ops — frontend demo

A React, TypeScript, Vite and Tailwind CSS frontend. The chat interface references the [shadcn chatbot template](https://github.com/shadcn-ui/chatbot-template) (MIT); the login screen references [shadcn login blocks](https://ui.shadcn.com/blocks/login).

## Run locally

Install Node.js 20.19+ or 22.12+ and npm:

```bash
cd frontend
npm install
npm run dev
```

Open the address printed by Vite (default: http://127.0.0.1:5173). Start the API at http://127.0.0.1:8000; Vite forwards `/api` requests to it. Alternatively, run the frontend, API and PostgreSQL from the repository root with `docker compose up --build -d`.

```bash
npm run test
npm run build
npm run preview
```

## Demo accounts

Register with an email, a password of at least eight characters and a display name. The UI uses the API to register, log in, validate and revoke JWT sessions. The token is stored in the tab's `sessionStorage` and checked again on reload. Email addresses are not verified; do not use real credentials. Accounts from the earlier browser-only demo must be registered again.

The selected demo role changes the interface only and is stored in the browser; it does not grant backend permissions. Conversations and sample profile details are stored in `localStorage` and remain after logout. Clear the browser's site data to remove them. Replies are predefined in `src/lib/demo.ts` and do not use an LLM or real documents. Fonts load from Google Fonts when available, with system fonts as a fallback.

## Password reset demo

Choose **Forgot password?** on the sign-in screen and enter the account email. In the local Compose demo, find the one-time link in `docker compose logs api`, open it, and set a new password. No email is sent. The link expires after 15 minutes; changing the password revokes existing sessions. This is for local demo use because the reset link is written to the API log.

## Demo work and approvals

Choose **Work management** in the navigation to create, update or delete tasks, review sample approval requests and inspect generated notifications. Data is stored in `localStorage`, shared within the browser and not synchronized with the backend. These are demo workflows, not real authorization, notification or approval services.
