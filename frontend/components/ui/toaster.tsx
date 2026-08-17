// Toaster simple - affichage éphémère de messages
import React from "react";

interface ToasterProps {
  message: string;
  type?: "success" | "error" | "warning" | "info";
}

export const Toaster: React.FC<ToasterProps> = ({ message, type = "info" }) => {
  // Affiche le message de manière statique (pas d'animation temporelle complexe)
  const variantClasses = {
    success: "bg-green-500 text-white",
    error: "bg-red-500 text-white",
    warning: "bg-yellow-500 text-black",
    info: "bg-blue-500 text-white",
  };
  
  return (
    <div className={`fixed bottom-4 left-1/2 -translate-x-1/2 px-6 py-3 rounded-md text-white text-sm font-medium shadow ${variantClasses[type]}`}>
      {message}
    </div>
  );
};
