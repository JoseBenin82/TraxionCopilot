/**
 * Monta unicamente la vista de la pestana activa. Las demas no se montan.
 */
export default function TabViewport({ tab }) {
  return (
    <div
      key={tab.id}
      className="tab-viewport transicion-entrada"
      role="tabpanel"
      id={`panel-${tab.id}`}
      aria-labelledby={`tab-${tab.id}`}
      tabIndex={0}
    >
      {tab.render()}
    </div>
  );
}
