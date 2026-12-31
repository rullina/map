using System;
using UnityEngine;

namespace Tavda3D
{
    // Lighting is an independent experiment. Never select a historical property by changing the clock.
    public sealed class TavdaDaylight
    {
        readonly Light light;
        readonly Material sky;
        readonly Quaternion rotation;
        readonly Color color, upper, middle, lower, fog;
        readonly float intensity;
        readonly Vector4 originalSun;
        static readonly string[] Dates = { "21 Jun", "20 Sep", "21 Dec" };
        static readonly int[] Months = { 6, 9, 12 };
        static readonly string[] LocalDates = { "21 июня", "20 сент.", "21 дек.", "23 июля" };
        internal bool IsGateExample => Active && selected == 3 && minute == 1078;
        int selected;
        int minute = 760;
        internal event Action SkyChanged;
        public bool Active { get; private set; }
        public TavdaSolarPosition Position { get; private set; }

        public TavdaDaylight(Light source, Material material)
        {
            light = source;
            sky = material;
            originalSun = sky.GetVector("_SunDir");
            rotation = light.transform.rotation;
            color = light.color;
            intensity = light.intensity;
            upper = RenderSettings.ambientSkyColor;
            middle = RenderSettings.ambientEquatorColor;
            lower = RenderSettings.ambientGroundColor;
            fog = RenderSettings.fogColor;
        }

        public void Set(int preset, int minuteOfDay)
        {
            if ((uint)preset >= Months.Length && !(SchoolLook.Active && preset==3)) throw new ArgumentOutOfRangeException(nameof(preset));
            if ((uint)minuteOfDay >= 1440) throw new ArgumentOutOfRangeException(nameof(minuteOfDay));
            selected = preset;
            minute = minuteOfDay;
            Active = true;
            // A reproducible low-angle lighting example. The actual instant of the panorama is unknown.
            var local = new DateTimeOffset(preset == 3 ? 2020 : 2026, preset == 3 ? 7 : Months[preset],
                preset == 3 ? 23 : preset == 1 ? 20 : 21,
                minute / 60, minute % 60, 0, TavdaSolarPosition.TavdaOffset);
            Position = TavdaSolarPosition.Evaluate(local);
            var sun = new Vector3((float)Position.X, (float)Position.Y, (float)Position.Z);
            float elevation = (float)Position.ElevationDegrees;
            float lightness = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(-9, 12, elevation));
            float warmth = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0, 23, elevation));
            light.transform.rotation = Quaternion.LookRotation(-sun, Vector3.up);
            light.intensity = intensity * Mathf.Sqrt(Mathf.Clamp01(sun.y / .62f));
            light.color = Color.Lerp(new Color(1, .51f, .28f), color, warmth);
            RenderSettings.ambientSkyColor = Color.Lerp(new Color(.09f, .12f, .20f), upper, lightness);
            RenderSettings.ambientEquatorColor = Color.Lerp(new Color(.053f, .069f, .107f), middle, lightness);
            RenderSettings.ambientGroundColor = Color.Lerp(new Color(.026f, .031f, .042f), lower, lightness);
            RenderSettings.fogColor = Color.Lerp(new Color(.05f, .074f, .13f), fog, lightness);
            sky.SetVector("_SunDir", sun);
            sky.SetFloat("_SolarPreview", 1);
            SkyChanged?.Invoke();
        }

        public void Restore()
        {
            if (!Active) return;
            Active = false;
            if (light)
            {
                light.transform.rotation = rotation;
                light.color = color;
                light.intensity = intensity;
            }
            RenderSettings.ambientSkyColor = upper;
            RenderSettings.ambientEquatorColor = middle;
            RenderSettings.ambientGroundColor = lower;
            RenderSettings.fogColor = fog;
            if (!sky) return;
            sky.SetVector("_SunDir", originalSun);
            sky.SetFloat("_SolarPreview", 0);
            SkyChanged?.Invoke();
        }

        public void Draw()
        {
            GUILayout.BeginArea(new Rect(459, 14, 326, 201), SchoolLook.Active ? "Тавда  /  Освещение" : "Tavda  /  Light study", GUI.skin.window);
            GUILayout.Label(SchoolLook.Active
                ? (selected==3 ? "2020    ·    UTC+05    ·    Пример света" : "2026    ·    UTC+05    ·    Освещение")
                : "2026    ·    Local time UTC+05    ·    Lighting only");
            int date = GUILayout.SelectionGrid(Active ? selected : -1, SchoolLook.Active ? LocalDates : Dates, SchoolLook.Active ? 4 : 3);
            if (date >= 0 && (!Active || date != selected)) Set(date, minute);
            int m = Mathf.RoundToInt(GUILayout.HorizontalSlider(minute, 0, 1439));
            if (m != minute) Set(selected, m);
            if (SchoolLook.Active)
                GUILayout.Label(Active ? $"{minute/60:00}:{minute%60:00}    Высота {Position.ElevationDegrees:F1}°    Азимут {Position.AzimuthDegrees:F1}°"
                    : "Выберите дату или время");
            else GUILayout.Label(Active ? $"{minute/60:00}:{minute%60:00}    Sun {Position.ElevationDegrees:F1}°    Bearing {Position.AzimuthDegrees:F1}°"
                : "Choose a date or move the time slider");
            if (GUILayout.Button(SchoolLook.Active ? "Вернуть исходный свет" : "Restore original inspection light")) Restore();
            GUILayout.Label(SchoolLook.Active ? "Меняется только свет." : "The building date and vegetation stay fixed.");
            GUILayout.EndArea();
        }
    }
}
