using System.Collections.Generic;
using UnityEngine;

namespace Tavda3D
{
    [System.Serializable]
    public struct TavdaTeleportPoint
    {
        public string Name;
        public Vector3 Position;
        public Vector3 LookTarget;
    }

    /// <summary>
    /// Smooth free-fly camera with scrollable teleport menu for the Q01 viewpoints.
    /// </summary>
    public class TavdaFreeCameraController : MonoBehaviour
    {
        public float moveSpeed = 35f;
        public float fastMultiplier = 4f;
        public float lookSensitivity = 2.2f;
        public List<TavdaTeleportPoint> teleportPoints = new List<TavdaTeleportPoint>();

        private Vector3 _mouse;
        private float _yaw;
        private float _pitch;
        private bool _showMenu;
        private Vector2 _scroll;

        public void MoveTo(TavdaTeleportPoint tp)
        {
            transform.position = tp.Position;
            transform.LookAt(tp.LookTarget);
            SyncRotation();
        }

        private void Start() => SyncRotation();

        private void SyncRotation()
        {
            var e = transform.eulerAngles;
            _yaw = e.y;
            _pitch = Mathf.DeltaAngle(0f, e.x);
        }

        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.Tab)) _showMenu = !_showMenu;

            Vector3 mouse = Input.mousePosition;
            Vector3 delta = mouse - _mouse;
            _mouse = mouse;
            if (Input.GetMouseButton(1) && !Input.GetMouseButtonDown(1))
            {
                _yaw += delta.x * .10f * lookSensitivity;
                _pitch = Mathf.Clamp(_pitch - delta.y * .10f * lookSensitivity, -85f, 85f);
                transform.eulerAngles = new Vector3(_pitch, _yaw, 0f);
            }

            float spd = (Input.GetKey(KeyCode.LeftControl) ? 1.65f : moveSpeed) * (Input.GetKey(KeyCode.LeftShift) ? fastMultiplier : 1f) * Time.deltaTime;
            Vector3 move = Vector3.zero;
            if (Input.GetKey(KeyCode.W)) move += transform.forward;
            if (Input.GetKey(KeyCode.S)) move -= transform.forward;
            if (Input.GetKey(KeyCode.D)) move += transform.right;
            if (Input.GetKey(KeyCode.A)) move -= transform.right;
            if (Input.GetKey(KeyCode.E)) move += Vector3.up;
            if (Input.GetKey(KeyCode.Q)) move -= Vector3.up;
            transform.position += move * spd;
        }

        private void OnGUI()
        {
            if (!_showMenu || teleportPoints == null || teleportPoints.Count == 0) return;
            GUILayout.BeginArea(new Rect(14, 14, 355, 225), $"Тавда · Q01 · Школа № 1   [Tab]", GUI.skin.window);
            GUILayout.Label("ПКМ + WASD/QE · V зелень · B детали");
            _scroll = GUILayout.BeginScrollView(_scroll);
            foreach (var tp in teleportPoints)
            {
                if (GUILayout.Button(tp.Name))
                    MoveTo(tp);
            }
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }
    }
}
