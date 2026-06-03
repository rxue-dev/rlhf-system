import { BrowserRouter, Routes, Route } from "react-router-dom";
import AnnotatorApp from "./components/AnnotatorApp";
import QualityOverview from "./components/QualityOverview";
import LabelerDetail from "./components/LabelerDetail";
import Anomalies from "./components/Anomalies";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<AnnotatorApp />} />
        <Route path="/quality" element={<QualityOverview />} />
        <Route path="/quality/labelers/:labelerId" element={<LabelerDetail />} />
        <Route path="/quality/anomalies" element={<Anomalies />} />
      </Routes>
    </BrowserRouter>
  );
}
