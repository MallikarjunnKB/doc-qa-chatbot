import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import "./styles/tokens.css";
import "./index.css";
import App from './App.tsx'
import { UserProvider } from "./user/UserContext";
import { ThemeProvider } from "./theme/ThemeContext.tsx";


createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider>
      <UserProvider>
        <App />
      </UserProvider>
    </ThemeProvider>
  </StrictMode>,
)
