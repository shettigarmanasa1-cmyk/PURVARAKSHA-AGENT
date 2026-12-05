import {
  createContext,
  useContext,
  useState
} from "react";

const DatasetContext = createContext(null);

export function DatasetProvider({ children }) {
  const [dataset, setDataset] = useState(null);
  const [quality, setQuality] = useState(null);

  function saveDataset(nextDataset, nextQuality) {
    setDataset(nextDataset);
    setQuality(nextQuality);
  }

  function removeDataset() {
    setDataset(null);
    setQuality(null);
  }

  return (
    <DatasetContext.Provider
      value={{
        dataset,
        quality,
        saveDataset,
        removeDataset
      }}
    >
      {children}
    </DatasetContext.Provider>
  );
}

export function useDataset() {
  const context = useContext(DatasetContext);

  if (!context) {
    throw new Error(
      "useDataset requires DatasetProvider."
    );
  }

  return context;
}
