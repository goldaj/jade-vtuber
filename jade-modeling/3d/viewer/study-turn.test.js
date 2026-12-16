import test from "node:test";
import assert from "node:assert/strict";
import { Bone, Quaternion, Vector3 } from "three";
import { studyTurn } from "./study-turn.js";

test("the two drawing poses turn the head locally over the gesture without accumulating", () => {
  const neck = new Bone(), head = new Bone();
  neck.add(head);
  neck.rotation.x = .18;
  head.rotation.z = -.05;
  const turn = studyTurn(head);
  const rest = head.quaternion.clone(), support = neck.quaternion.clone();
  for (const degrees of [20, 20, -20, 0, 100, -500, undefined, NaN]) {
    const limit = Math.max(-20, Math.min(20, degrees || 0));
    const yaw = new Quaternion().setFromAxisAngle(new Vector3(0,1,0), limit * Math.PI / 180);
    const expected = rest.clone().multiply(yaw);
    turn(degrees, () => assert.ok(head.quaternion.angleTo(expected) < 1e-6));
    assert.deepEqual(head.quaternion.toArray(), rest.toArray());
    assert.deepEqual(neck.quaternion.toArray(), support.toArray());
  }
  head.rotation.x = .075;
  const moved = head.quaternion.toArray();
  assert.throws(() => turn(20, () => { throw Error("Context lost"); }), /Context lost/);
  assert.deepEqual(head.quaternion.toArray(), moved);
});
