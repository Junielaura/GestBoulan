import { useEffect } from "react";
import { usePathname } from "next/navigation";

export const useErrorBoundary = (error: Error | undefined) => {
  const pathname = usePathname();

  useEffect(() => {
    if (error) {
      console.error("Frontend Error:", error, pathname);
    }
  }, [error, pathname]);
};

export default useErrorBoundary;