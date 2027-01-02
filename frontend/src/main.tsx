import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import "./styles/tokens.css";
import "./index.css";
import App from './App.tsx'
import { UserProvider } from "./features/user/UserProvider";
import { ThemeProvider } from "./features/theme/ThemeProvider";

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <ThemeProvider>
      <UserProvider>
        <App />
      </UserProvider>
    </ThemeProvider>
  </StrictMode>
)
