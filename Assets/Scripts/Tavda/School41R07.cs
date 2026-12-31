using System;
using System.IO;
using System.Security.Cryptography;
using UnityEngine;

namespace Tavda3D
{
    // One substitution inside SchoolL46.Skin.Build, on the 4.146 m return.
    // All coordinates here are local to q16_46, origin (-619,24,-656).
    internal static class School41R07
    {
        internal delegate void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d,
                                    int rgb, int role, int seed);

        const int Stone = 2;
        const string Ground = "1D31C9C5CB49949AE676B4E48674948B98CA761232D72E81A71F8504B657BDBF";

        // The approach heights belong to a particular ground triangulation.
        // Fail closed before emitting any geometry if either input has moved.
        internal static bool SameApproaches()
        {
            if (!GroundMatches()) return false;
            try
            {
                using var file = File.OpenRead(Path.Combine(Application.streamingAssetsPath,"quarters","q16_46.bytes"));
                using var sha = SHA256.Create();
                return BitConverter.ToString(sha.ComputeHash(file)).Replace("-", "") == "FC9AD8A31E1F2A7C51CCB4BEE2BF5B40C611C0B2C263BAEA2AF56BE186E9548C";
            }
            catch (IOException) {return false;}
            catch (UnauthorizedAccessException) {return false;}
        }

        static bool GroundMatches()
        {
            try
            {
                using var input = File.OpenRead(Path.Combine(Application.streamingAssetsPath,
                                                           "quarters", "q16_ground.bytes"));
                if (input.Length != 238725) return false;
                using var sha = SHA256.Create();
                return BitConverter.ToString(sha.ComputeHash(input)).Replace("-", "") == Ground;
            }
            catch (IOException) { return false; }
            catch (UnauthorizedAccessException) { return false; }
            catch (CryptographicException) { return false; }
        }

        static bool Near(Vector3 v, float x, float y, float z)
            => (v - new Vector3(x,y,z)).sqrMagnitude < .000001f;

        internal static bool TryBuild(Vector3 west, Vector3 east, Vector3 left, Vector3 right,
                                      Action<float,float,int> entrance, Quad face)
        {
            if (!Near(west,-78.015106f,-2.502773f,-72.808708f) ||
                !Near(east,-15.861683f,-2.502773f,-54.162693f) ||
                !Near(left,-9.734129f,-2.186557f,-43.331306f) ||
                !Near(right,-5.763003f,-2.186557f,-42.140186f) ||
                !GroundMatches()) return false;

            // OSM 1865216021 (entrance=main). Only the axis is sourced.
            // Reuse the closed entrance and its original unlettered glass treatment.
            entrance(2.160f,22.122f,16);
            Vector3 side = (right-left).normalized;
            Vector3 normal = Vector3.Cross(Vector3.up,side);
            Vector3 door = left + side*2.160f;
            door.y = -1.885f;
            // Close the underside of the sill on the lower end of the cross slope.
            Vector3 p = door-side*1.14f+normal*.308f;
            Vector3 q = door+side*1.14f+normal*.308f;
            Vector3 drop = Vector3.up*.073f;
            Vector3 back = normal*.24f;
            face(p-drop,p,q,q-drop,0x626866,Stone,0);
            face(q-drop,q,q-back,q-back-drop,0x626866,Stone,0);

            Vector3 along = (east-west).normalized;
            Apron(west+along*10.771f,along,3.32028f,-1.609935f,true,face);
            Apron(west+along*54.379f,along,2.91274f,-1.991800f,false,face);
            return true;
        }

        // M05/19 suggests dark paving and a lighter perimeter. Both outlines,
        // tones and the small widening at the outer edge are preview choices.
        static void Apron(Vector3 centre, Vector3 along, float reach, float baseY, bool west, Quad face)
        {
            Vector3 outward = Vector3.Cross(Vector3.up,along);
            const float start = .305f; // 5 mm under the existing threshold lip
            const int rows = 8;
            const int last = 7;
            Vector3 skirt = Vector3.up*.038f;

            Vector3 Point(int col, int row)
            {
                float t = (float)row/rows;
                float w = 1.12f + .10f*t*t*t*t*t;
                float inset = (col==0 || col==7) ? 0 : (col==1 || col==6) ? .078f :
                              (col==2 || col==5) ? .088f : .21f;
                float x = col<=3 ? inset-w : w-inset;
                // Slightly skewed sidewalk edge, measured on q16_ground.
                float depth = start + t*(reach-.009345f*x-start);
                Vector3 pt = centre + along*x + outward*depth;
                float h = baseY + .0141696f*x - .0472319f*depth;
                if (west) h = Mathf.Min(h,-1.5198843f-.0330783f*x-.0614063f*depth);
                pt.y = h + .020f - .008f*t;
                return pt;
            }

            for (int row=0; row<rows; ++row)
            {
                Vector3 a=Point(0,row), d=Point(0,row+1);
                face(a-skirt,a,d,d-skirt,0x78776e,Stone,0);
                for (int col=0; col<last; ++col)
                {
                    Vector3 b=Point(col+1,row), c=Point(col+1,row+1);
                    int colour = (col==0 || col==6) ? 0xb8b6a9 :
                                 (col==1 || col==5) ? 0x696862 :
                                 col==3 ? 0x878684 : 0x82827d;
                    face(a,b,c,d,colour,Stone,0);
                    if (row==rows-1) face(d-skirt,d,c,c-skirt,0x747371,Stone,0);
                    a=b; d=c;
                }
                face(d-skirt,d,a,a-skirt,0x78776e,Stone,0);
            }
        }
    }
}
