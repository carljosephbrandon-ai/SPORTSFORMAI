import { useEffect, useState } from "react";

function SettingsModal({
  open,
  loading,
  saving,
  settings,
  onClose,
  onSave,
}) {
  const [backend, setBackend] = useState("grounding_dino");
  const [owlv2Confidence, setOwlv2Confidence] = useState("0.30");
  const [groundingDinoConfidence, setGroundingDinoConfidence] = useState("0.32");

  useEffect(() => {
    if (!settings) {
      return;
    }
    setBackend(settings.backend || "grounding_dino");
    setOwlv2Confidence(String(settings.owlv2_confidence ?? 0.3));
    setGroundingDinoConfidence(String(settings.grounding_dino_confidence ?? 0.32));
  }, [settings]);

  if (!open) {
    return null;
  }

  const defaults = settings?.defaults || {
    backend: "grounding_dino",
    owlv2_confidence: 0.3,
    grounding_dino_confidence: 0.32,
  };

  const resetSelectedToDefault = () => {
    if (backend === "owlv2") {
      setOwlv2Confidence(String(defaults.owlv2_confidence));
    } else {
      setGroundingDinoConfidence(String(defaults.grounding_dino_confidence));
    }
  };

  const resetAllToDefaults = () => {
    setBackend(defaults.backend || "grounding_dino");
    setOwlv2Confidence(String(defaults.owlv2_confidence));
    setGroundingDinoConfidence(String(defaults.grounding_dino_confidence));
  };

  const submit = (event) => {
    event.preventDefault();
    void onSave({
      backend,
      owlv2_confidence: Number(owlv2Confidence),
      grounding_dino_confidence: Number(groundingDinoConfidence),
    });
  };

  return (
    <div className="modal-backdrop" role="presentation" onClick={onClose}>
      <div
        className="settings-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="settings-modal-title"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="settings-modal-header">
          <h2 id="settings-modal-title">Settings</h2>
        </div>
        {loading && !settings ? (
          <p className="settings-loading">Loading settings...</p>
        ) : (
          <form className="settings-form" onSubmit={submit}>
            <label className="settings-field">
              <span>Detector Backend</span>
              <select
                value={backend}
                onChange={(event) => setBackend(event.target.value)}
                disabled={saving}
              >
                <option value="grounding_dino">Grounding DINO</option>
                <option value="owlv2">OWL-V2</option>
              </select>
            </label>

            <label className="settings-field">
              <span>Grounding DINO Confidence</span>
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={groundingDinoConfidence}
                onChange={(event) => setGroundingDinoConfidence(event.target.value)}
                disabled={saving}
              />
              <small>Default: {defaults.grounding_dino_confidence}</small>
            </label>

            <label className="settings-field">
              <span>OWL-V2 Confidence</span>
              <input
                type="number"
                min="0"
                max="1"
                step="0.01"
                value={owlv2Confidence}
                onChange={(event) => setOwlv2Confidence(event.target.value)}
                disabled={saving}
              />
              <small>Default: {defaults.owlv2_confidence}</small>
            </label>

            <div className="settings-actions">
              <button
                type="button"
                onClick={resetSelectedToDefault}
                disabled={saving}
              >
                Reset Selected Default
              </button>
              <button type="button" onClick={resetAllToDefaults} disabled={saving}>
                Reset All Defaults
              </button>
              <button type="button" onClick={onClose} disabled={saving}>
                Cancel
              </button>
              <button type="submit" disabled={saving}>
                {saving ? "Saving..." : "Save"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

export default SettingsModal;
