using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
namespace Tavda3D
{
    // Owner's local desktop tour. Movement outside saved viewpoints is always free.
    internal sealed class SchoolVisit:MonoBehaviour
    {
        internal static SchoolVisit Current;
        internal static bool HideStandard => Current && Current.index>=0 && Current.world && Current.world.loadDistrict;
        TavdaWorldBootstrap world;
        TavdaInteriors rooms;
        TavdaFreeCameraController f;
        Dictionary<string,SchoolCameraReview.Pose> byKey;
        public static readonly string[] Stops={
            "18-walk|У ворот школы № 1","19-entrance|Главный вход","u31-pediment|Сандрик и оконные рамы",
            "u32-gym|Торец спортзала","11-stems|Клумбы у крыльца","03-grove|Деревья у ограды","12-classroom|Первый этаж · учебный класс",
            "13-library|Первый этаж · библиотека","15-computers|Второй этаж · кабинет информатики","10-courtyard|Школьный двор",
            "u34-school-wheelpaths|Народная улица","lenina-4|Поворот на улицу 9 Января","lenina-5|Улица 9 Января",
            "lenina-6|Пролетарская улица","lenina-7|Улица Ленина, 46","shop-48|Улица Ленина, 48","lenina-9|Переход у парка",
            "park-fence|Ограда ГПКиО","lenina-10|От ворот парка","avenue-high|Вид вдоль улицы Ленина",
            "site-Q15|Дом с красной крышей","site-Q34|Деревянный фасад","school-block|Школьный квартал",
            "u45-rail-west|Белое ограждение у дороги","u49-west-panicles|Травы у школьной ограды",
            "u50-gate-fan|Калитка и петли","u48-brace-west|Уличная опора и провода",
            "u47-peel|Штукатурка на торце спортзала","u46-pollard-gate|Обрезанный ствол · июль 2020",
            "u39_lane|Проезд между гаражами",
            "gate-west|От ворот вдоль улицы Пушкина",
            "parking-tracks|Следы шин у ограды",
            "auto-v01-01|Стоянка у школы",
            "across-entry|На другой стороне улицы Пушкина",
            "roadgreen-fence|Обочина на Народной улице",
            "corner-front|Поворот на улицу 9 Января",
            "retail-west|Витрины на улице Ленина",
            "summer-match-west|У ворот · июль, пример света",
            "summer-match-east|К перекрёстку · июль",
            "summer-opp-register245|Напротив школы · июль",
            "r09-leaves|Двери школы","r10-outside|Козырёк у входа",
            "r11-drop|Карниз вдоль фасада","r15-grove|Берёзы у школы",
            "r17-stems|Клумбы у крыльца","r18-west-weld|Ограда вдоль улицы",
            "r22-blue|Подъезды на улице 9 Января",
            "r23-middle-stack|Балконы на улице Ленина",
            "r24-corner|Угловой вход у дома № 48"
        };
        int index=-1;
        float until;
        bool hidden, tourLight;
        string label;
        GUIStyle large,small;
        public static SchoolVisit Attach(TavdaWorldBootstrap w,SchoolCameraReview.Roll roll){
            var panel=w.gameObject.AddComponent<SchoolVisit>();
            panel.rooms=w.GetComponent<TavdaInteriors>();
            panel.world=w;
            panel.f=Camera.main.GetComponent<TavdaFreeCameraController>();
            panel.byKey=new Dictionary<string,SchoolCameraReview.Pose>();
            foreach(var p in roll.views)panel.byKey.Add(p.key,p);
            foreach(var item in Stops)if(!panel.byKey.ContainsKey(item.Split('|')[0]))throw new InvalidDataException(item);
            Current=panel;
            return panel;
        }
        void OnDestroy(){if(Current==this)Current=null;}
        public void Show(int n){
            if(!world||!world.loadDistrict||!f||!f.enabled||rooms.Current>=0||rooms.MenuOpen)return;
            index=(n+Stops.Length)%Stops.Length;
            string[] loc=Stops[index].Split('|');
            var v=byKey[loc[0]];
            world.SetStudy(true,v.Study);
            // Preserve a manually chosen clock when leaving an example.
            if (tourLight && world.Daylight.IsGateExample) world.Daylight.Restore();
            tourLight = v.light=="summer" && !world.Daylight.Active;
            if (tourLight) v.ApplyLight(world.Daylight);
            f.MoveTo(new TavdaTeleportPoint{Name=loc[1],Position=v.p,LookTarget=v.t,StudyFloor=v.floor,VerticalFieldOfView=v.fov});
            until=Time.unscaledTime+8;label=loc[1];
        }
        internal void ResumeTour(){
            f.CloseVisitMenu();
            Show(Mathf.Max(index,0));
        }
        public void Room(){
            if(!world||!world.loadDistrict||!f||!f.enabled||rooms.Current>=0||rooms.MenuOpen)return;
            rooms.ReturnToCity();
            rooms.ToggleCatalogue();
            for(int i=0;i<rooms.Views.Count;i++)if(rooms.Views[i].id=="fiction-H08"){rooms.Visit(i);return;}
        }
        void Update(){
            if(!Application.isFocused||!world.loadDistrict||rooms.Current>=0||rooms.MenuOpen||!f||!f.enabled)return;
            if(Input.GetKeyDown(KeyCode.Tab)||Input.GetKeyDown(KeyCode.I))until=0;
            if(f.VisitMenu || Input.GetKeyDown(KeyCode.Tab) || Input.GetKeyDown(KeyCode.M) ||
               Input.GetKeyDown(KeyCode.F6) || Input.GetKeyDown(KeyCode.F7) || Input.GetKeyDown(KeyCode.F) ||
               Input.GetKeyDown(KeyCode.Escape) || Input.GetKeyDown(KeyCode.P) || Input.GetKeyDown(KeyCode.I))return;
            if(Input.GetKeyDown(KeyCode.F1))hidden=!hidden;
            if(Input.GetKeyDown(KeyCode.F2))Show(index-1);
            if(Input.GetKeyDown(KeyCode.F3))Show(index+1);
            if(Input.GetKeyDown(KeyCode.F4)&&!Input.GetKey(KeyCode.LeftAlt)&&!Input.GetKey(KeyCode.RightAlt))Room();
            if(Input.GetKeyDown(KeyCode.F5))Show(0);
            if(Input.GetKeyDown(KeyCode.T)||Input.GetKeyDown(KeyCode.Y))
            {
                if (tourLight && world.Daylight.IsGateExample) world.Daylight.Restore();
                tourLight=false;
                until=0;
            }
        }
        static void Fill(Rect r,Color c){
            var prev=GUI.color;GUI.color=c;GUI.DrawTexture(r,Texture2D.whiteTexture);GUI.color=prev;
        }
        void OnGUI(){
            if(SchoolCameraReview.Clean||hidden||!world||!world.loadDistrict||!f||!f.enabled||rooms.Current>=0||rooms.MenuOpen||index<0||f.VisitMenu)return;
            if(large==null){
                large=new GUIStyle(GUI.skin.label){fontSize=20,fontStyle=FontStyle.Bold,alignment=TextAnchor.MiddleLeft};
                small=new GUIStyle(large){fontSize=14,fontStyle=FontStyle.Normal};
                large.normal.textColor=Color.white;small.normal.textColor=new Color(.87f,.91f,.91f);
            }
            var baseColor=new Color(.043f,.086f,.099f,.91f);
            var accent=new Color(.98f,.72f,.23f);
            if(Time.unscaledTime<until){
                Fill(new Rect(24,24,437,77),baseColor);
                Fill(new Rect(24,24,4,77),accent);
                GUI.Label(new Rect(43,32,390,22),$"ТАВДА     /     {(index+1):00}   ИЗ   {Stops.Length}     /     ИГРОВОЙ МАКЕТ",small);
                GUI.Label(new Rect(43,54,410,35),label,large);
            }
            int bottom=Screen.height-(f.FollowingGround?98:58);
            Fill(new Rect(24,bottom,Mathf.Min(Screen.width-48,912),36),baseColor);
            string context=f.SchoolFloor ? "I   Этажи и фасад" : f.CanDrive ? "P   Пешком      F7   Испытание машины" : "P   Вернуться к полёту";
            GUI.Label(new Rect(38,bottom,914,36),$"F2 / F3   Точки маршрута      F4   Жилой дом      F5   Школа      {context}      F1   Скрыть подсказки",small);
        }
    }
}
