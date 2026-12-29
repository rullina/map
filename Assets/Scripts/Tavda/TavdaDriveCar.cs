using UnityEngine;

namespace Tavda3D
{
    // Springs carry the wheels. Only the chassis is a rigid collision shape.
    // Wheel forces depend on the surface, never on the selected route or test.
    public sealed class TavdaDriveCar : MonoBehaviour
    {
        internal const float Step = .01f;
        const float Radius = .315f, Travel = .09f, Axle = 1.275f, HalfTrack = .735f;
        const float Mass = 1250, Spring = Mass * 9.81f / (4 * Travel);
        const float WheelInertia = 1.2f;
        static readonly Vector2[] Arc = Circle();

        internal Rigidbody Body { get; private set; }
        internal float FrontLoad { get; private set; }
        internal float SpinSlip { get; private set; }
        internal float AxleDrop { get; private set; }
        internal float PeakRise { get; private set; }
        internal float Speed => Body.linearVelocity.magnitude;
        internal bool Supported { get; private set; }
        internal bool Stuck => held >= 300;
        internal float TravelWhileHeld => (Body.position - contactStart).magnitude;

        readonly Transform[] wheels = new Transform[4];
        readonly float[] angles = new float[4], omega = new float[4];
        MeshCollider road;
        int held;
        float steering;
        Vector3 contactStart;

        static Vector2[] Circle()
        {
            // The finite tyre bridges a narrow crack. A single point at the
            // hub would send the wheel through the near face of a sharp lip.
            var arc = new Vector2[29];
            int i = 0;
            for (int deg = -72; deg <= 72; deg += 3)
            {
                if (Mathf.Abs(deg) > 9 && deg % 6 != 0) continue;
                float angle = deg * Mathf.Deg2Rad;
                arc[i++] = new Vector2(Mathf.Sin(angle), Mathf.Cos(angle)) * Radius;
            }
            return arc;
        }

        internal void Build(MeshCollider lane, Shader shader)
        {
            road = lane;
            var belly = gameObject.AddComponent<BoxCollider>();
            belly.size = new Vector3(1.52f, .62f, 3.84f);
            belly.center = new Vector3(0, .455f, 0);
            belly.sharedMaterial = new PhysicsMaterial("Underbody")
            {
                staticFriction = .68f, dynamicFriction = .52f, bounciness = 0
            };
            Body = gameObject.AddComponent<Rigidbody>();
            Body.mass = Mass;
            Body.centerOfMass = new Vector3(0, .51f, 0);
            Body.sleepThreshold = 0;
            Body.solverIterations = 12;
            TavdaTrialBody.Build(transform,shader);
            for (int i = 0; i < wheels.Length; ++i)
                wheels[i] = TavdaTrialWheel.Build(transform, shader, (i & 1) != 0).transform;
        }

        internal void Place(Vector3 position, Quaternion rotation)
        {
            Body.position = position;
            Body.rotation = rotation;
            Body.linearVelocity = Body.angularVelocity = Vector3.zero;
            held = 0;
            contactStart = position;
            steering = SpinSlip = FrontLoad = AxleDrop = PeakRise = 0;
            Supported = false;
            for (int i = 0; i < wheels.Length; ++i)
            {
                omega[i] = angles[i] = 0;
                wheels[i].SetLocalPositionAndRotation(Hub(i),Quaternion.identity);
            }
        }

        static Vector3 Hub(int i) => new Vector3((i & 1) == 0 ? -HalfTrack : HalfTrack,
            Radius, i < 2 ? Axle : -Axle);

        void OnCollisionEnter(Collision c) => ReadSupport(c);
        void OnCollisionStay(Collision c) => ReadSupport(c);
        void ReadSupport(Collision c)
        {
            if (c.collider != road) return;
            for (int i = 0; i < c.contactCount; ++i)
                if (c.GetContact(i).normal.y > .7f) Supported = true;
        }

        void Wheel(int i, float throttle, bool brake)
        {
            bool driven = i < 2;
            var hub = Hub(i);
            var pivot = Body.position + Body.rotation * hub;
            var up = Body.rotation * Vector3.up;
            var turn = Quaternion.Euler(0, driven ? steering : 0, 0);
            var facing = Body.rotation * turn * Vector3.forward;
            float drop = Travel;
            Vector3 contact = default, normal = default;
            foreach (Vector2 p in Arc)
            {
                const float raise = .35f;
                var ray = new Ray(pivot + facing * p.x + up * raise, -up);
                if (!road.Raycast(ray,out var hit,raise + p.y + Travel)) continue;
                float gap = hit.distance - raise - p.y;
                if (gap >= drop) continue;
                drop = gap;
                contact = hit.point;
                normal = (up * p.y - facing * p.x) / Radius;
            }
            PeakRise = Mathf.Max(PeakRise, -drop);
            float drive = 0, rolling = 0;
            if (driven && !brake)
            {
                float speed = Vector3.Dot(Body.linearVelocity, facing) * Mathf.Sign(throttle);
                // Low gear. Engine torque tapers with speed. Wheels without
                // support spin up to the limiter, exerting no drive force.
                drive = 620 * throttle * Mathf.Clamp01((2.05f - speed) * 2.5f)
                    * Mathf.Clamp01((55 - omega[i] * Mathf.Sign(throttle)) / 8);
            }
            float torque = drive - omega[i] * .34f;
            if (drop < Travel)
            {
                Vector3 velocity = Body.GetPointVelocity(contact);
                float load = Mathf.Clamp((Travel - drop) * Spring -
                    3650 * Vector3.Dot(velocity, normal), 0, 11200);
                Vector3 tangent = Vector3.ProjectOnPlane(facing, normal).normalized;
                Vector3 across = Vector3.Cross(normal, tangent);
                rolling = Vector3.Dot(velocity, tangent);
                // Solve F = k*(omega_next*r-v) and I*deltaOmega/dt = T-F*r
                // together, then cap both axes against the same friction disk.
                const float k = 3100;
                float forward = brake ? -rolling * 3600 :
                    k * ((omega[i] + torque * Step / WheelInertia) * Radius - rolling)
                    / (1 + k * Radius * Radius * Step / WheelInertia);
                float lateral = -Vector3.Dot(velocity, across) * 4800;
                var friction = Vector2.ClampMagnitude(new Vector2(forward, lateral), .78f * load);
                torque -= Radius * friction.x;
                Body.AddForceAtPosition(normal * load + tangent * friction.x + across * friction.y, contact);
                if (driven) FrontLoad += load;
            }
            omega[i] = brake ? 0 : omega[i] + torque * Step / WheelInertia;
            angles[i] = (angles[i] + omega[i] * Step * Mathf.Rad2Deg) % 360;
            wheels[i].SetLocalPositionAndRotation(hub - Vector3.up * drop,
                turn * Quaternion.Euler(angles[i],0,0));
            if (driven)
            {
                SpinSlip += .5f * Mathf.Abs(Radius * omega[i] - rolling);
                AxleDrop += .5f * drop;
            }
        }

        internal void Advance(PhysicsScene scene, float throttle, float steer = 0, bool brake = false)
        {
            steering = Mathf.MoveTowards(steering, 29 * steer, 90 * Step);
            FrontLoad = SpinSlip = AxleDrop = 0;
            Supported = false;
            for (int i = 0; i < wheels.Length; ++i) Wheel(i,throttle,brake);
            scene.Simulate(Step);

            // Telemetry only. This branch cannot change forces or motion.
            if (throttle < .9f || brake || !Supported || Speed >= .09f ||
                FrontLoad > 600 || AxleDrop < .07f || SpinSlip < 1)
                held = 0;
            else
            {
                if (held == 0 || TravelWhileHeld > .08f)
                {
                    contactStart = Body.position;
                    held = 0;
                }
                ++held;
            }
        }
    }
}
