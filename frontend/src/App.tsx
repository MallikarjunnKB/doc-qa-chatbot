
import { useEffect, useState } from "react";
import { getHealth } from "./api/client";

function App() {
  const [apiStatus, setApiStatus] = useState("checking...");

  useEffect(() => {
    getHealth()
      .then((data) => {
        setApiStatus(data.status);
      })
      .catch(() => {
        setApiStatus("error");
      });
  }, []);

  return (
    <div>
      <h1>Document Q&A Chatbot</h1>
      <p>API: {apiStatus}</p>
    </div>
  );
}

export default App;
