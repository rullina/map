// SPDX-License-Identifier: MIT
using System;

namespace Tavda3D
{
    /// <summary>Geometric direction to the Sun at the Tavda grid origin, without atmospheric refraction.</summary>
    public readonly struct TavdaSolarPosition
    {
        // docs/WORKFLOW.md, Spatial contract. The entire map shares one directional light.
        public const double LatitudeDegrees = 58.043420;
        public const double LongitudeDegrees = 65.274283;
        public static readonly TimeSpan TavdaOffset = TimeSpan.FromHours(5);

        public readonly double AzimuthDegrees;    // Clockwise from true north in [0, 360).
        public readonly double ElevationDegrees;  // Negative below the horizon.
        public readonly double X, Y, Z;          // Unit vector toward the Sun, east/up/south.

        const double Rad = Math.PI / 180;
        static readonly DateTime J2000 = new DateTime(2000, 1, 1, 12, 0, 0, DateTimeKind.Utc);

        TavdaSolarPosition(double east, double up, double south)
        {
            X = east;
            Y = up;
            Z = south;
            AzimuthDegrees = (Math.Atan2(east, -south) / Rad + 360) % 360;
            ElevationDegrees = Math.Atan2(up, Math.Sqrt(east * east + south * south)) / Rad;
        }

        /// <summary>Uses the supplied offset. Pass TavdaOffset when constructing modern local dates.</summary>
        public static TavdaSolarPosition Evaluate(DateTimeOffset instant)
        {
            DateTime utc = instant.UtcDateTime;
            double days = (utc - J2000).TotalDays;

            // US Naval Observatory approximation: https://aa.usno.navy.mil/faq/sun_approx
            double anomaly = (357.529 + 0.98560028 * days) * Rad;
            double meanLongitude = (280.459 + 0.98564736 * days) % 360;
            double longitude = (meanLongitude + 1.915 * Math.Sin(anomaly) + 0.020 * Math.Sin(2 * anomaly)) * Rad;
            double tilt = (23.439 - 0.00000036 * days) * Rad;
            double sinLongitude = Math.Sin(longitude);
            double rightAscension = Math.Atan2(Math.Cos(tilt) * sinLongitude, Math.Cos(longitude));
            double sinDeclination = Math.Sin(tilt) * sinLongitude;
            double cosDeclination = Math.Sqrt(1 - sinDeclination * sinDeclination);

            // The equation of time in angular units. Whole turns cancel in the horizon rotation.
            double correction = meanLongitude * Rad - rightAscension;
            double hourAngle = (15 * (utc.TimeOfDay.TotalHours - 12) + LongitudeDegrees) * Rad + correction;

            // Horizon components from https://aa.usno.navy.mil/faq/alt_az, with south positive.
            double sinLatitude = Math.Sin(LatitudeDegrees * Rad);
            double cosLatitude = Math.Cos(LatitudeDegrees * Rad);
            double meridian = cosDeclination * Math.Cos(hourAngle);
            return new TavdaSolarPosition(
                -cosDeclination * Math.Sin(hourAngle),
                meridian * cosLatitude + sinDeclination * sinLatitude,
                meridian * sinLatitude - sinDeclination * cosLatitude);
        }
    }
}
