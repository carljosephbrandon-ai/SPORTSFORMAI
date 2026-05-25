import { ANGLE_OPTIONS } from "../../config/constants";

function AngleChartQuadrant({
  activeAngleKey,
  setActiveAngleKey,
  chartHasData,
  chartWidth,
  chartHeight,
  chartPadding,
  chartYTicks,
  chartXTicks,
  yScale,
  xScale,
  selectedSeriesPath,
  goldenSeriesPath,
  playbackCursorX,
  activeAngleLabel,
  formatYTick,
}) {
  return (
    <div className="quadrant angle-chart-quadrant">
      <div className="angle-chart-panel">
        <div className="angle-chart-header">
          <div className="angle-chart-title">Metric Comparison</div>
          <select
            className="angle-chart-select"
            value={activeAngleKey}
            onChange={(event) => setActiveAngleKey(event.target.value)}
          >
            {ANGLE_OPTIONS.map((option) => (
              <option key={option.key} value={option.key}>
                {option.label}
              </option>
            ))}
          </select>
        </div>
        {chartHasData ? (
          <>
            <svg
              className="angle-chart-svg"
              viewBox={`0 0 ${chartWidth} ${chartHeight}`}
              preserveAspectRatio="none"
            >
              <rect
                x={chartPadding.left}
                y={chartPadding.top}
                width={chartWidth - chartPadding.left - chartPadding.right}
                height={chartHeight - chartPadding.top - chartPadding.bottom}
                className="angle-chart-plot-bg"
              />
              {chartYTicks.map((value, index) => (
                <g key={`y-${index}`}>
                  <line
                    x1={chartPadding.left}
                    y1={yScale(value)}
                    x2={chartWidth - chartPadding.right}
                    y2={yScale(value)}
                    className="angle-chart-grid-line"
                  />
                  <text
                    x={chartPadding.left - 6}
                    y={yScale(value) + 4}
                    textAnchor="end"
                    className="angle-chart-axis-label"
                  >
                    {formatYTick ? formatYTick(value) : Math.round(value)}
                  </text>
                </g>
              ))}
              {chartXTicks.map((value, index) => (
                <g key={`x-${index}`}>
                  <line
                    x1={xScale(value)}
                    y1={chartPadding.top}
                    x2={xScale(value)}
                    y2={chartHeight - chartPadding.bottom}
                    className="angle-chart-grid-line"
                  />
                  <text
                    x={xScale(value)}
                    y={chartHeight - 8}
                    textAnchor="middle"
                    className="angle-chart-axis-label"
                  >
                    {value.toFixed(1)}s
                  </text>
                </g>
              ))}
              {goldenSeriesPath ? (
                <path
                  d={goldenSeriesPath}
                  className="angle-chart-series angle-chart-series-golden"
                />
              ) : null}
              {selectedSeriesPath ? (
                <path
                  d={selectedSeriesPath}
                  className="angle-chart-series angle-chart-series-current"
                />
              ) : null}
              <line
                x1={playbackCursorX}
                y1={chartPadding.top}
                x2={playbackCursorX}
                y2={chartHeight - chartPadding.bottom}
                className="angle-chart-playhead"
              />
            </svg>
            <div className="angle-chart-legend">
              <span className="legend-item">
                <span className="legend-line legend-current" />
                Current ({activeAngleLabel})
              </span>
              <span className="legend-item">
                <span className="legend-line legend-golden" />
                Golden ({activeAngleLabel})
              </span>
            </div>
          </>
        ) : (
          <p className="quadrant-placeholder">
            No pose time series available yet for this metric.
          </p>
        )}
      </div>
    </div>
  );
}

export default AngleChartQuadrant;
