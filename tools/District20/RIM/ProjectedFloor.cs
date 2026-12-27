// Flat ray double over the actual projected walk triangles. No terrain generation.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using UnityEngine;

sealed class ProjectedFloor
{
    readonly Dictionary<(int, int), List<(Vector3, Vector3, Vector3)>> bins = new();
    public readonly List<Vector3> Poses = new();
    static int Bin(float v) => (int)MathF.Floor(v / 32);

    public ProjectedFloor(string path, IEnumerable<string> ids)
    {
        using var doc = JsonDocument.Parse(File.ReadAllBytes(path));
        var root = doc.RootElement;
        var selected = root.GetProperty("cells").EnumerateArray().Select(x => x.GetString()).ToArray();
        if (selected.Length != 25 || !new HashSet<string>(selected).SetEquals(ids))
            throw new InvalidDataException("Unexpected district cell selection");
        Vector3 XZ(JsonElement p) => new Vector3(p[0].GetSingle(), 0, p[2].GetSingle());
        var origin = XZ(root.GetProperty("origin_world"));
        var v = root.GetProperty("walk_vertices").EnumerateArray().Select(p => origin+XZ(p)).ToArray();
        var t = root.GetProperty("walk_triangles").EnumerateArray().Select(i => i.GetInt32()).ToArray();
        for (int i=0; i<t.Length; i+=3)
        {
            var a=v[t[i]];
            var b=v[t[i+1]];
            var c=v[t[i+2]];
            int left=Bin(MathF.Min(a.x,MathF.Min(b.x,c.x))), right=Bin(MathF.Max(a.x,MathF.Max(b.x,c.x)));
            int top=Bin(MathF.Min(a.z,MathF.Min(b.z,c.z))), bottom=Bin(MathF.Max(a.z,MathF.Max(b.z,c.z)));
            for (int x=left; x<=right; x++)
            for (int z=top; z<=bottom; z++)
            {
                if (!bins.TryGetValue((x,z), out var list)) bins[(x,z)] = list = new();
                list.Add((a,b,c));
            }
        }
        foreach (var row in root.GetProperty("exits").EnumerateArray())
        {
            var center = new Vector3(row[3].GetSingle(), 0, row[4].GetSingle());
            var angle = row[5].GetSingle() * (MathF.PI/180);
            var reach = new Vector3(MathF.Sin(angle), 0, -MathF.Cos(angle))*6;
            Poses.Add(center-reach);
            Poses.Add(center);
            Poses.Add(center+reach);
        }
        if (Poses.Count != 513) throw new InvalidDataException("Expected 171 district axes");
    }

    // Upward triangles project clockwise in XZ. Include exact edge contact.
    public bool Contains(Vector3 p)
    {
        if (!bins.TryGetValue((Bin(p.x),Bin(p.z)), out var list)) return false;
        bool Inside(Vector3 a, Vector3 b) =>
            ((double)b.x-a.x)*((double)p.z-a.z) <= ((double)b.z-a.z)*((double)p.x-a.x);
        foreach (var (a,b,c) in list)
            if (Inside(a,b) && Inside(b,c) && Inside(c,a)) return true;
        return false;
    }
}
