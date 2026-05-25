import AngleChartQuadrant from "./AngleChartQuadrant";
import CameraQuadrant from "./CameraQuadrant";
import PlaybackQuadrant from "./PlaybackQuadrant";

function MainQuadrants({
  camera,
  angleChart,
  selectedPlayback,
  goldenPlayback,
}) {
  return (
    <section className="main-content">
      <section className="main-quadrants">
        <CameraQuadrant {...camera} />

        <AngleChartQuadrant {...angleChart} />

        <PlaybackQuadrant
          className="quadrant playback-quadrant playback-quadrant-selected"
          emptyText="Select a video from the list."
          speedKeyPrefix="selected-"
          {...selectedPlayback}
        />

        <PlaybackQuadrant
          className="quadrant playback-quadrant playback-quadrant-golden"
          emptyText="Drop a video in the golden template field to load bottom-right."
          speedKeyPrefix="golden-"
          {...goldenPlayback}
        />
      </section>
    </section>
  );
}

export default MainQuadrants;
