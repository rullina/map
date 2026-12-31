using System;
using System.IO;
using UnityEngine;

namespace Tavda3D
{
    // Keep the original district unchanged until explicitly inspected.
    public sealed partial class TavdaStudies
    {
        [Serializable] class ParcelIndex { public Parcel[] objects; }
        [Serializable] class Parcel
        {
            public string id,cell,address,epoch,edition;
            public float[] world_xyz,front_eye,target;
            public float verticalFov;
            public int replaces,frame;
            public Shape glb,collision;
            public Remainder[] retained;
        }
        Parcel[] parcels=Array.Empty<Parcel>();
        Transform district;
        TavdaWorldBootstrap world;
        GameObject[] originals;
        bool Together(int index,int other) => index==other ||
            (!string.IsNullOrEmpty(parcels[index].edition) && parcels[index].edition==parcels[other].edition);
        internal int ParcelFrame(int index) => parcels[index].frame;
        internal bool Selected(int other) => ActiveParcel>=0 && Together(ActiveParcel,other);
        internal GameObject LotAt(int i) => lots[i];
        internal GameObject OriginalAt(int i) => originals[i];
        internal GameObject SelectedLot => ActiveParcel<0 ? null : lots[ActiveParcel];
        internal GameObject HiddenLot => ActiveParcel<0 ? null : originals[ActiveParcel];
        internal string ParcelId(int index) => parcels[index].id;
        // These poses require the optional shop and its solid stair, not the district proxy.
        internal bool AtLenina48 => ActiveParcel>=0 && ParcelId(ActiveParcel)=="Q16-128848227";
        internal TavdaTeleportPoint ShopView(bool landing)
        {
            if (!AtLenina48) throw new InvalidOperationException("Inspect Q16-128848227 first");
            return new TavdaTeleportPoint {
                Name=landing ? "48, улица Ленина · площадка" : "48, улица Ленина · от дороги",
                Position=landing ? new Vector3(-619.61306f,25.66f,-676.66515f) : new Vector3(-614.24995f,23.82937f,-690.85684f),
                LookTarget=landing ? new Vector3(-617.05458f,24.99f,-675.53193f) : new Vector3(-617.25638f,24.12f,-679.31181f),
                VerticalFieldOfView=landing ? 64 : 52
            };
        }
        TavdaKirova street;
        GameObject[] lots;
        public int ActiveParcel { get; private set; } = -1;
        public int ParcelCount => parcels.Length;
        public string ParcelName(int index)
        {
            var lot=parcels[index];
            return lot.address.Replace(" Street, Tavda","")+"  /  "+lot.epoch+
                (string.IsNullOrEmpty(lot.edition) ? "" : "  /  63–67");
        }

        void ReadParcels(Transform group,TavdaKirova row)
        {
            district=group;
            world=group.parent.GetComponent<TavdaWorldBootstrap>();
            street=row;
            parcels=JsonUtility.FromJson<ParcelIndex>(File.ReadAllText(Path.Combine(path,"parcels.json"))).objects;
            lots=new GameObject[parcels.Length];
            originals=new GameObject[parcels.Length];
        }
        // Historical 59 belongs to the dated street, independently of the 57 inspection.
        Transform CreateHistorical59(TavdaKirova.Site fallback)
        {
            var file=Path.Combine(path,"fire59.json");
            if (!File.Exists(file))
                return street.AddHistorical(FilePath("historical-59.bytes"),fallback);
            var parcel=JsonUtility.FromJson<Parcel>(File.ReadAllText(file));
            if (parcel.replaces!=274846205 || parcel.epoch!="2019-06" || parcel.cell!="Q02")
                throw new InvalidDataException("Unexpected 59 Kirova observation");
            var lot=new GameObject("2019 Q02 274846205");
            lot.SetActive(false);
            lot.transform.SetParent(street.transform,false);
            lot.transform.position=Point(parcel.world_xyz);
            Attach(lot.transform,parcel.glb,false);
            Attach(lot.transform,parcel.collision,true,true);
            return lot.transform;
        }

        // A parcel can replace an independently authored lot, never a whole
        // street. Keep its original parent so street comparisons stay exclusive.
        GameObject ExistingLot(Parcel p)
        {
            if (p.replaces==0) return null;
            if (p.cell=="Q02" && street.Lots.TryGetValue(p.replaces,out var original))
                return original.gameObject;
            foreach (var block in world.Neighborhoods)
                if (block.Cell==p.cell && block.Sites.TryGetValue(p.replaces,out var lot))
                    return lot;
            throw new InvalidDataException("Missing source lot for "+p.id);
        }

        internal void LeaveReplacedLayer(bool kirova)
        {
            if (HiddenLot && (parcels[ActiveParcel].cell=="Q02")==kirova) HideParcel();
        }

        internal void LeaveEastLayer()
        {
            if (ActiveParcel>=0 && parcels[ActiveParcel].cell=="Q04") HideParcel();
        }

        void HideParcel(bool restoreCorridor=true)
        {
            if (ActiveParcel<0) return;
            for (int i=0;i<lots.Length;i++)
            {
                if (!Selected(i)) continue;
                lots[i].SetActive(false);
                SwapParts(i,false);
                if (originals[i]) originals[i].SetActive(true);
            }
            ActiveParcel=-1;
            SelectVerge(false);
            if (restoreCorridor && SchoolLook.Active && Enabled && Current==0) CorridorLots(true);
        }

        void PrepareParcel(int index)
        {
            var parcel=parcels[index];
            bool modular=parcel.cell=="Q01" || parcel.cell=="Q04";
            if (modular) PrepareParts(index);
            var prior=originals[index]=modular ? null : ExistingLot(parcel);
            if (!lots[index])
            {
                var tile=prior ? prior.transform.parent :
                    parcel.cell=="Q04" ? world.East.Studies.transform :
                    district.Find(modular ? "Q01/q01_g3_ne_row" : parcel.cell);
                if (!tile) throw new InvalidDataException(parcel.cell);
                var lot=new GameObject(parcel.id);
                lot.SetActive(false);
                lot.transform.SetParent(tile,false);
                lot.transform.position=Point(parcel.world_xyz);
                try
                {
                    Attach(lot.transform,parcel.glb,false);
                    Attach(lot.transform,parcel.collision,true,true);
                }
                catch
                {
                    UnityEngine.Object.Destroy(lot);
                    throw;
                }
                lots[index]=lot;
            }
        }

        internal GameObject CorridorShop { get; private set; }
        internal void CorridorLots(bool visible)
        {
            if (!district) { CorridorShop=null; return; }
            BuildingContext(visible);
            CorridorShop=null;
            for(int i=0;i<parcels.Length;i++) {
                if(!(parcels[i].id=="Q16-128848227" || parcels[i].id=="Q33-128818913" || parcels[i].id=="Q14-274846259" || parcels[i].id=="Q15-273447653" || parcels[i].id=="Q20-129176850" || parcels[i].id=="Q22-274846127" || parcels[i].id=="Q34-336079959"))continue;
                if(visible)PrepareParcel(i);
                if(lots[i])lots[i].SetActive(visible);
                if(visible&&parcels[i].id=="Q16-128848227")CorridorShop=lots[i];
            }
        }
        public TavdaTeleportPoint InspectParcel(int index)
        {
            var parcel=parcels[index];
            // Build every member before changing visibility. In particular, the
            // old fence at 63 intersects the September shed and boards at 65.
            for (int i=0;i<lots.Length;i++)
                if (Together(index,i)) PrepareParcel(i);
            SelectFrame(true,parcel.frame,inspecting:true);
            var prior=originals[index];
            if (prior && parcel.cell=="Q02" && !world.Detailed) world.ShowKirova(true);
            if (prior && parcel.cell!="Q02" && !world.NeighborhoodDetail)
                world.ShowNeighborhoods(true);
            if (parcel.cell=="Q04" && !world.EastDetailed) world.ShowEast(true);
            ActiveParcel=index;
            SelectVerge(parcel.id=="Q02-274846201");
            for (int i=0;i<lots.Length;i++)
            {
                if (!Selected(i)) continue;
                if (originals[i]) originals[i].SetActive(false);
                SwapParts(i,true);
                lots[i].SetActive(true);
            }
            Physics.SyncTransforms();
            return new TavdaTeleportPoint { Name=ParcelName(index),Position=Point(parcel.front_eye),
                LookTarget=Point(parcel.target),VerticalFieldOfView=parcel.verticalFov>0 ? parcel.verticalFov : 46 };
        }
    }
}
