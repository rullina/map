# PowerShell 7. Run from the working Map root or pass -Map <path>.
param([string]$Map = (Get-Location).Path)
$ErrorActionPreference = 'Stop'
$loader = "$PSScriptRoot/../../../Assets/Scripts/Tavda/TavdaQuarterMesh.cs"
$source = Get-Content $loader -Raw
$source = $source.Substring(0,$source.IndexOf('        internal static GameObject'))
$source = $source.Replace('using UnityEngine;', 'using System.Linq;').Replace('using UnityEngine.Rendering;', '')
$source = $source.Replace('internal static class TavdaQuarterMesh', 'public static class QuarterTest')
# Compile the actual reader, material rules and compact writer. Model Unity's synchronous mesh copies.
$source += @'
        internal struct Vector3 { public float x,y,z; }
        internal struct Color32 { public byte r,g,b,a; }
        class Mesh
        {
            internal Vector3[] vertices;
            internal int[] triangles;
            internal void SetVertices(Vector3[] points, int offset, int count)
            {
                vertices = new Vector3[count];
                Array.Copy(points,offset,vertices,0,count);
            }
            internal void SetTriangles(List<int> ids,int submesh)
            {
                if(submesh!=0) throw new InvalidDataException("Wrong submesh");
                triangles=ids.ToArray();
            }
        }
        static bool Same(Vector3 a,Vector3 b) =>
            BitConverter.SingleToInt32Bits(a.x)==BitConverter.SingleToInt32Bits(b.x) &&
            BitConverter.SingleToInt32Bits(a.y)==BitConverter.SingleToInt32Bits(b.y) &&
            BitConverter.SingleToInt32Bits(a.z)==BitConverter.SingleToInt32Bits(b.z);
        static int[] Verify(string file,Vector3[] source,List<int> original)
        {
            var used=original.Distinct().OrderBy(x=>x).ToArray();
            var copy=(Vector3[])source.Clone();
            for(int pass=0;pass<2;pass++)
            {
                var mesh=new Mesh();
                SetCollision(mesh,source,new List<int>(original));
                if(mesh.vertices.Length!=used.Length || mesh.triangles.Length!=original.Count)
                    throw new InvalidDataException("Wrong mesh size "+file);
                for(int i=0;i<source.Length;i++)
                    if(!Same(copy[i],source[i])) throw new InvalidDataException("Changed render mesh "+file);
                for(int i=0;i<original.Count;i++)
                {
                    int id=mesh.triangles[i];
                    if(used[id]!=original[i] || !Same(copy[original[i]],mesh.vertices[id]))
                        throw new InvalidDataException("Corner "+i+" in "+file);
                }
            }
            return new[]{source.Length,used.Length,original.Count/3};
        }
        public static void Boundary()
        {
            var v=new Vector3[70000];
            v[1].x=-0f;
            v[69999].z=1f;
            // Different source IDs at the same coordinates, reused and reversed.
            for(int i=0;i<32;i++) Verify("sparse",v,new(){69999,1,3,3,4,69999});
            Verify("dense",new Vector3[3],new(){2,0,1,1,0,2});
        }
        public static int[] Check(string file,int faces,bool enabled)
        {
            var p=Read(file,faces);
            var old=new List<int>();
            for(int i=0;i<p.names.Length;i++)
                if(enabled && Solid(p.names[i])) old.AddRange(p.indices[i]);
            return old.Count==0 ? new int[3] : Verify(file,p.vertices,old);
        }
    }
}
'@
Add-Type -TypeDefinition $source
[Tavda3D.QuarterTest]::Boundary()
$stream = Join-Path $Map 'Assets/StreamingAssets'
function Read-Manifest($path) { Get-Content "$stream/$path" -Raw | ConvertFrom-Json }
function Test-Module($path,$triangles,$enabled,$group='initial') {
    $r = [Tavda3D.QuarterTest]::Check("$stream/$path",$triangles,$enabled)
    [PSCustomObject]@{ File=$path; Group=$group; Before=$r[0]; After=$r[1]; Faces=$r[2]; Saved=12*($r[0]-$r[1]) }
}
$rows = @(
    foreach ($cell in (Read-Manifest 'quarters/district.json').cells) {
        $prefix = $cell.ToLowerInvariant()
        foreach ($part in (Read-Manifest "quarters/$($prefix)_override.json").modules) {
            $enabled = $part.cache -notmatch '(_ground|^q08_(patches|garden)|^q23_(soil|trees|yard))\.bytes$'
            Test-Module "quarters/$($part.cache)" $part.triangles $enabled
        }
    }
    foreach ($folder in 'Paired/Q03','Paired/Q06','East','Kirova') {
        $parts = switch ($folder) {
            'East' { (Read-Manifest 'East/index.json').parts }
            'Kirova' { (Read-Manifest 'Kirova/sites.json').modules }
            default { (Read-Manifest "$folder/parts.json").parts }
        }
        foreach ($part in $parts) { Test-Module "$folder/$($part.cache)" $part.triangles $true }
    }
    foreach ($part in (Read-Manifest 'Details/index.json').parts) {
        Test-Module "Details/$($part.file)" $part.triangles $part.solid
    }
)
$byName = @{}
foreach ($row in $rows) { $byName[$row.File] = $row }
foreach ($parcel in (Read-Manifest 'Details/parcels.json').objects) {
    foreach ($part in $parcel.retained) {
        $file = "Details/$($part.file)"
        $name = ($part.target -split '/')[-1]
        $src = if ($name -like 'Retained *.bytes') { 'East/' + $name.Substring(9) }
               elseif ($name -eq 'plants-strip') { "Details/$name.bytes" }
               else { "quarters/$name.bytes" }
        $row = Test-Module $file $part.triangles $true 'lazy'
        if ($row.Faces -ne $part.physical -or $byName[$src].Faces -ne $part.previousSolid) { throw "Wrong mask $file" }
        $rows += $row
    }
}
$rows
