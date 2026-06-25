import { Navigate } from "react-router-dom";

/** Legacy route — unified profile lives at /profile (matches mobile Artisans hub). */
export default function ExpertProfileEditor() {
  return <Navigate to="/profile" replace />;
}
