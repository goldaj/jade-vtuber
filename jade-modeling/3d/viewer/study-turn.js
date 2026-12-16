// The workshop can pose the neck against a turned reference drawing. A
// live AR camera never drives this turn. Restore the mixer pose immediately
// after each draw, even during a camera orbit paused on one expression.
export function studyTurn(head) {
  const saved = head.quaternion.clone();
  return (degrees, draw) => {
    if (!degrees || !Number.isFinite(degrees)) return draw();
    saved.copy(head.quaternion);
    try {
      head.rotateY(Math.max(-20, Math.min(20, degrees)) * Math.PI / 180);
      return draw();
    } finally {
      head.quaternion.copy(saved);
    }
  };
}

// The two approved 768×1024 drawings have a larger field of view than the
// front portrait. The atelier and the reproducible renders use one lens.
export function drawingCamera(side) {
  const sign = side === "left" ? 1 : -1;
  const radius = 1.72, height = .522;
  return {
    name: side, yaw: sign*2.5, pitch: 4.5, studyYaw: -sign*20,
    target: [.015*sign, 1.065, -.027], radius, height,
    verticalFov: Math.atan(height/(2*radius))*360/Math.PI,
    mouthOpen: side === "left" ? .76 : 0, mouthForm: .72,
  };
}
