"use client";

import { createContext, useContext, useEffect, useState } from 'react';
import { WS_URL, API_TOKEN } from './config';

const WSContext = createContext();

export function WSProvider({ children }) {
  const [lastMessage, setLastMessage] = useState(null);
  const [isConnected, setIsConnected] = useState(false);

  useEffect(() => {
    let ws;
    let pingInterval;
    
    const connect = () => {
      const token = API_TOKEN.replace('Bearer ', '');
      ws = new WebSocket(`${WS_URL}?token=${token}`);
      
      ws.onopen = () => {
        setIsConnected(true);
        pingInterval = setInterval(() => {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send("ping");
          }
        }, 10000);
      };
      
      ws.onmessage = (event) => {
        if (event.data === "pong") return;
        try {
          const data = JSON.parse(event.data);
          setLastMessage(data);
          window.dispatchEvent(new CustomEvent('ws_message', { detail: data }));
        } catch (e) {
          console.error("Failed to parse WS message", e);
        }
      };
      
      ws.onclose = () => {
        setIsConnected(false);
        clearInterval(pingInterval);
        setTimeout(connect, 3000);
      };
    };
    
    connect();
    
    return () => {
      clearInterval(pingInterval);
      if (ws) ws.close();
    };
  }, []);

  return (
    <WSContext.Provider value={{ lastMessage, isConnected }}>
      {children}
    </WSContext.Provider>
  );
}

export const useWS = () => useContext(WSContext);
