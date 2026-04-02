# 🎨 Frontend (React)

Modern web interface for PhotoFinder built with React 19, Vite, and TailwindCSS. Provides a clean UI to connect Google Drive folders, upload face images, and view matching photo results.

## Screenshots

The interface consists of three main sections:
1. **Drive Connect** — Enter a Google Drive folder URL and trigger indexing
2. **Search Uploader** — Upload/drag-drop a face image to search
3. **Photo Grid** — Displays all matching photos with thumbnails

## Role in Architecture

```
Browser  ──▶  Frontend React (:5173)  ──▶  API Gateway (:5001)
```

This is a client-side SPA that communicates exclusively with the API Gateway via REST endpoints.

## Project Structure

```
frontend_react/
├── index.html                # HTML entry point
├── src/
│   ├── main.tsx              # React entry point
│   ├── App.tsx               # Main app component (state management, layout)
│   ├── App.css               # App-specific styles
│   ├── index.css             # Global styles & TailwindCSS imports
│   ├── vite-env.d.ts         # Vite type declarations
│   ├── components/
│   │   ├── DriveConnect.tsx   # Google Drive URL input + index trigger
│   │   ├── SearchUploader.tsx # Face image uploader (drag & drop, HEIC support)
│   │   └── PhotoGrid.tsx     # Results display grid with thumbnails
│   ├── lib/                  # Utility functions
│   └── types/                # TypeScript type definitions
├── public/                   # Static assets
├── package.json              # Dependencies & scripts
├── vite.config.ts            # Vite configuration
├── tailwind.config.js        # TailwindCSS configuration
├── tsconfig.json             # TypeScript configuration
└── README.md                 # This file
```

## Components

### `DriveConnect`
- Text input for Google Drive folder URL
- "Connect & Index" button that sends `POST /index` to API Gateway
- Displays indexing status and stats on completion

### `SearchUploader`
- Drag-and-drop zone for face image upload
- Supports JPG, PNG, and HEIC (iPhone photos via `heic2any` conversion)
- Sends `POST /search` (multipart/form-data) to API Gateway
- Shows loading state during search

### `PhotoGrid`
- Displays search results in a responsive grid layout
- Shows matched person ID and total count
- Renders Google Drive thumbnail images

## Tech Stack

- **React 19** — UI framework
- **Vite 7** — Build tool & dev server
- **TypeScript** — Type safety
- **TailwindCSS 3** — Utility-first CSS framework
- **Axios** — HTTP client for API requests
- **react-dropzone** — Drag-and-drop file uploads
- **heic2any** — Client-side HEIC → JPEG conversion
- **lucide-react** — Icons
- **Radix UI** — Accessible UI primitives

## Setup

```bash
cd frontend_react
npm install
```

### Configuration

The API Gateway URL is configured in `SearchUploader.tsx` and `DriveConnect.tsx`. By default it points to `http://localhost:5001`.

### Run (Development)

```bash
npm run dev
```

Opens at `http://localhost:5173`

### Build (Production)

```bash
npm run build
```

Output goes to `dist/`

## Scripts

| Command | Description |
|---------|-------------|
| `npm run dev` | Start Vite dev server with HMR |
| `npm run build` | TypeScript check + production build |
| `npm run lint` | Run ESLint |
| `npm run preview` | Preview production build locally |
