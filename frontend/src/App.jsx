import ExistingApp from "./ExistingApp";
import { DatasetProvider } from "./hooks/DatasetContext";
import "./styles/dataset.css";

export default function App() {
  return (
    <DatasetProvider>
      <ExistingApp/>
    </DatasetProvider>
  );
}
