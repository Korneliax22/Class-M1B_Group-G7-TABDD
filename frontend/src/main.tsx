import { createRoot } from 'react-dom/client'
import '@picocss/pico/css/pico.min.css'
import './index.css'
import App from './App.tsx'

// no StrictMode: in dev it runs every useEffect twice, which would log each POI view twice in MongoDB
createRoot(document.getElementById('root')!).render(<App />)
