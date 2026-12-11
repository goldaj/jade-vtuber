import { MathUtils, Matrix4, Vector3 } from "three";

// The tracker uses east/up/south (metres) and describes the matched camera frame.
// The caller passes the crop of that same frame for the displayed canvas.
export function applyMatchedCamera(camera, basis, pose, crop) {
  const rotation = new Matrix4().makeBasis(
    new Vector3(...basis.right), new Vector3(...basis.up), new Vector3(...basis.back)
  );
  camera.position.set(pose.x, pose.height, pose.z);
  camera.quaternion.setFromRotationMatrix(rotation);
  camera.aspect = crop.tx / crop.ty;
  camera.fov = MathUtils.radToDeg(2 * Math.atan(crop.ty));
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
}

export function applyPlacement(group, anchor) {
  group.position.set(anchor.x, 0, anchor.z);
  group.rotation.set(0, anchor.yaw, 0);
}
