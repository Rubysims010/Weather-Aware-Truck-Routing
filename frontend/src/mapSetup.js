// MapLibre 6 does its heavy map work in a background "worker" file.
// When Vite bundles the app, MapLibre can no longer find that file on its own
// (symptom: the map shows pins but no roads, lines or dots, and the console says
// "Worker failed to load"). So we tell it exactly where the worker file is.
import { setWorkerUrl } from 'maplibre-gl'
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?worker&url'

setWorkerUrl(workerUrl)
