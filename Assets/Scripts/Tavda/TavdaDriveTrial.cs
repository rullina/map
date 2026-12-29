using System;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace Tavda3D
{
    // Explicitly labelled, removable test equipment beside the park entrance.
    // The district renderer and its orientation pass stay on the city camera.
    public sealed partial class TavdaDriveTrial : MonoBehaviour
    {
        static readonly Vector3 Forward = new Vector3(.956306225f, 0, .292366899f);
        static readonly Vector3 Centre = new Vector3(-632.899687f, 20.797978f, -737.725397f)
            - 17 * Forward + Vector3.up * (.6f - 17 * .014417f);
        static readonly Quaternion Heading = Quaternion.LookRotation(Forward);
        static readonly string[] Names = { "Ровное покрытие", "Выбоина  ·  5 см",
            "Размыв  ·  42,5 см", "Объезд размыва" };

        TavdaWorldBootstrap world;
        TavdaInteriors rooms;
        TavdaFreeCameraController flight;
        Camera view;
        Scene scene;
        PhysicsScene physics;
        TavdaDriveCar car;
        TavdaDriveSurface surface;
        Vector3 oldEye;
        Quaternion oldLook;
        float oldFov;
        double accumulator;
        int route, pose, entered, study;
        bool verifying, wasStudy, waitForRelease, returning, quitting;
        static bool otherReview;
        Vector3 Local => Quaternion.Inverse(Heading) * (car.Body.position - Centre);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
        static void CheckModes()
        {
            var args = Environment.GetCommandLineArgs();
            bool Has(string flag) => Array.IndexOf(args, flag) >= 0;
            otherReview = Has("-verifyTavda") || Has("-perfTavda") || Has("-checkEast") || Has("-checkKirova");
            // The comparison branches skip Open entirely.
            if (otherReview && Has("-verifyTraction")) Application.Quit(23);
        }

        internal static void Open(TavdaWorldBootstrap city, bool check)
        {
            if (otherReview) return;
            // Let the room and camera handle their own transitions in either Update order.
            if (!check && Input.GetKeyDown(KeyCode.F7) && (!Application.isFocused ||
                Input.GetKeyDown(KeyCode.F) || Input.GetKeyDown(KeyCode.F6) || Input.GetKeyDown(KeyCode.Escape) ||
                Input.GetKeyDown(KeyCode.M) || Input.GetKeyDown(KeyCode.Tab) || Input.GetKeyDown(KeyCode.P) ||
                Input.GetKeyDown(KeyCode.I) || Input.GetKeyDown(KeyCode.G))) return;
            var camera = Camera.main;
            var controller = camera ? camera.GetComponent<TavdaFreeCameraController>() : null;
            var interiors = city.GetComponent<TavdaInteriors>();
            if (!city.loadDistrict || !city.Kirova || city.Studies == null ||
                !controller || !controller.CanDrive || !interiors || interiors.MenuOpen ||
                interiors.Current >= 0 || !interiors.enabled)
            {
                if (check) Application.Quit(23);
                return;
            }
            var drive = city.GetComponent<TavdaDriveTrial>();
            if (!drive) drive = city.gameObject.AddComponent<TavdaDriveTrial>();
            drive.world = city;
            drive.flight = controller;
            drive.rooms = interiors;
            drive.view = camera;
            drive.verifying = check;
            drive.Begin();
        }

        void Begin()
        {
            if (!scene.IsValid())
            {
                scene = SceneManager.CreateScene("Drive trial", new CreateSceneParameters(LocalPhysicsMode.Physics3D));
                physics = scene.GetPhysicsScene();
                var lane = new GameObject("Removable trial surface");
                SceneManager.MoveGameObjectToScene(lane, scene);
                lane.transform.SetPositionAndRotation(Centre, Heading);
                var shader = Resources.Load<Material>("Q01_Lit").shader;
                surface = new TavdaDriveSurface(lane, shader);
                var vehicle = new GameObject("Front wheel drive");
                SceneManager.MoveGameObjectToScene(vehicle, scene);
                car = vehicle.AddComponent<TavdaDriveCar>();
                car.Build(surface.Floor, shader);
            }
            surface.Floor.gameObject.SetActive(true);
            car.gameObject.SetActive(true);
            oldEye = view.transform.position;
            oldLook = view.transform.rotation;
            oldFov = view.fieldOfView;
            wasStudy = world.Studies.Enabled;
            study = world.Studies.Current;
            if (world.Detailed && !wasStudy) world.SetStudy(true, study);
            world.enabled = rooms.enabled = flight.enabled = false;
            entered = Time.frameCount;
            waitForRelease = !Application.isFocused;
            pose = 0;
            enabled = true;
            Restart(2);
            Aim();
            if (verifying) StartCoroutine(Review());
        }

        void Leave()
        {
            surface.Floor.gameObject.SetActive(false);
            car.gameObject.SetActive(false);
            if (wasStudy != world.Studies.Enabled) world.SetStudy(wasStudy,study);
            view.transform.SetPositionAndRotation(oldEye,oldLook);
            view.fieldOfView = oldFov;
            returning = true;
            if (verifying) ResumeCity();
        }

        static bool Moving() => Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.S) ||
            Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.D);

        void LateUpdate()
        {
            // The city must not inherit the exit edge or a held driving key.
            if (returning && Application.isFocused && !Moving() && !Input.GetKey(KeyCode.Space)) ResumeCity();
        }

        void ResumeCity()
        {
            returning = false;
            enabled = false;
            world.enabled = rooms.enabled = flight.enabled = true;
        }

        void OnApplicationFocus(bool focused)
        {
            if (focused) return;
            accumulator = 0;
            waitForRelease = true;
        }

        void OnApplicationQuit()
        {
            quitting = true;
            if (verifying) Debug.Log("[Drive] OnApplicationQuit");
        }

        void OnDestroy()
        {
            // Do not queue another scene operation during Player shutdown.
            if (!quitting && scene.IsValid() && scene.isLoaded && gameObject.scene.isLoaded)
                SceneManager.UnloadSceneAsync(scene);
        }

        void Restart(int trial)
        {
            route = trial;
            surface.Set(Math.Min(route, 2));
            float side = route == 3 ? 1.85f : TavdaDriveSurface.Track;
            car.Place(Centre + Heading * new Vector3(side,.025f,-7),Heading);
            Physics.SyncTransforms();
            for (int j = 0; j < 80; ++j) car.Advance(physics,0,0,true);
            accumulator = 0;
        }

        bool OutsideLane => Mathf.Abs(Local.x) > 2.34f || Mathf.Abs(Local.z) > 9;

        void Update()
        {
            if (verifying || returning || Time.frameCount == entered) return;
            if (!Application.isFocused) { OnApplicationFocus(false); return; }
            if (Input.GetKeyDown(KeyCode.Escape) || Input.GetKeyDown(KeyCode.F7)) { Leave(); return; }
            if (waitForRelease)
            {
                if (Moving() || Input.GetKey(KeyCode.Space)) return;
                waitForRelease = false;
            }
            if (Input.GetKeyDown(KeyCode.C)) pose = (pose + 1) % 4;
            if (Input.GetKeyDown(KeyCode.R)) Restart(route);
            for (int i = 0; i < Names.Length; i++)
                if (Input.GetKeyDown(KeyCode.Alpha1 + i)) Restart(i);
            float Axis(KeyCode a, KeyCode b) => (Input.GetKey(a) ? 1 : 0) - (Input.GetKey(b) ? 1 : 0);
            // The map is mirrored after rendering. Positive local X is screen left.
            float steer = Axis(KeyCode.A, KeyCode.D), drive = Axis(KeyCode.W, KeyCode.S);
            bool brake = Input.GetKey(KeyCode.Space);
            accumulator += Math.Min(Time.unscaledDeltaTime, .1f);
            while (accumulator >= TavdaDriveCar.Step)
            {
                accumulator -= TavdaDriveCar.Step;
                car.Advance(physics,drive,steer,brake);
                if (OutsideLane)
                {
                    Restart(route);
                    break;
                }
            }
            Aim();
        }

        void Aim()
        {
            Vector3 eye, target;
            float fov;
            switch (pose)
            {
                case 1:
                    eye = new Vector3(5.1f,1.28f,2.9f);
                    target = new Vector3(0,.49f,.34f); fov = 33;
                    break;
                case 2:
                    eye = new Vector3(2.83f,.32f,1.54f);
                    target = new Vector3(0,.20f,1.19f); fov = 34;
                    break;
                case 3:
                    eye = new Vector3(1.15f,7.85f,-3.45f);
                    target = new Vector3(0,0,1.88f); fov = 57;
                    break;
                default:
                    eye = new Vector3(.83f,2.46f,-5.6f);
                    target = new Vector3(0,.55f,1.72f); fov = 47;
                    break;
            }
            var bearing = Quaternion.LookRotation(Vector3.ProjectOnPlane(car.Body.rotation * Vector3.forward,Vector3.up));
            view.fieldOfView = fov;
            view.transform.SetPositionAndRotation(car.Body.position + bearing * eye,
                bearing * Quaternion.LookRotation(target-eye));
        }

        GUIStyle label;
        void OnGUI()
        {
            if (Event.current.type != EventType.Repaint) return;
            label ??= new GUIStyle(GUI.skin.label)
                { padding = new RectOffset(0,0,0,0), wordWrap = false };
            float scale = Mathf.Clamp(Screen.width / 1500f,.68f,1.5f);
            var previous = GUI.matrix;
            var tint = GUI.color;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale,scale,1));
            float width = Screen.width / scale, height = Screen.height / scale;
            var gold = new Color(1,.78f,.37f);
            var cyan = new Color(.54f,.91f,.84f);
            void Pad(float x,float y,float w,float h)
            {
                GUI.color = new Color(.05f,.085f,.11f,.90f);
                GUI.DrawTexture(new Rect(x,y,w,h),Texture2D.whiteTexture);
                GUI.color = Color.white;
            }
            void Text(float x,float y,int size,Color colour,string text)
            {
                label.normal.textColor = colour;
                label.fontSize = size;
                GUI.Label(new Rect(x,y,width-x,size + 9),text,label);
            }
            if (returning || (waitForRelease && !verifying))
            {
                Pad(22,height-66,width-44,46);
                Text(42,height-55,17,gold,returning
                    ? "Возврат в город    /    Отпустите W, A, S, D и пробел"
                    : "Пауза    /    Вернитесь в окно и отпустите W, A, S, D и пробел");
                GUI.matrix = previous;
                GUI.color = tint;
                return;
            }
            Pad(22,22,405,101);
            Text(41,34,15,cyan,"ТАВДА     /     ИСПЫТАТЕЛЬНЫЙ УЧАСТОК");
            Text(40,56,24,Color.white,$"0{route+1}     {Names[route]}");
            Text(41,91,16,Color.white,"Профиль условный  ·  Передний привод");
            float left = width-348;
            Pad(left,22,326,131);
            Text(left+18,33,21,car.Stuck ? gold : cyan,car.Stuck ? "Застряли на днище" :
                car.Supported ? "Касание днищем" : $"{car.Speed * 3.6f:F1} км/ч");
            Text(left+18,64,16,Color.white,$"Опора спереди      {car.FrontLoad / 1000:F2} кН");
            Text(left+18,91,16,Color.white,$"Пробуксовка          {car.SpinSlip:F1} м/с");
            Text(left+18,118,16,Color.white,$"Ход вниз                 {car.AxleDrop * 1000:F0} мм");
            Pad(22,height-66,width-44,46);
            // Reserve each key group its own column. The old fixed label
            // wrapped the exit hint below the footer on a 1600 px capture.
            float unit = (width-84) / 100;
            void Hint(float column, string key, string action)
            {
                float x = 42 + unit * column;
                Text(x,height-55,17,cyan,key);
                float advance = label.CalcSize(new GUIContent(key)).x + 9;
                Text(x+advance,height-55,17,Color.white,action);
            }
            Hint(0, "W / S", "Вперёд и назад");
            Hint(20, "A / D", "Руль");
            Hint(32, "Пробел", "Тормоз");
            Hint(48, "1–4", "Участок");
            Hint(61, "C", "Камера");
            Hint(72, "R", "Сначала");
            Hint(84, "F7 / Esc", "В город");
            GUI.matrix = previous;
            GUI.color = tint;
        }
    }
}
