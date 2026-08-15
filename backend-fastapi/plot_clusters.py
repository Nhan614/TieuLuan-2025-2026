import sys, os, math
sys.path.insert(0, ".")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from app.database.session import SessionLocal
from app.models.depot import Depot
from app.models.order import Order
from app.models.vehicle import Vehicle
from app.services.routing_service import RoutingService

COLORS = ["#2196F3","#FF9800","#4CAF50","#9C27B0","#F44336","#00BCD4","#FF5722","#8BC34A"]
OUTPUT_PATH = os.path.join("..", "KMeans_Visualization.png")

def main():
    db = SessionLocal()
    try:
        depot = db.query(Depot).first()
        orders = db.query(Order).all()
        vehicles = db.query(Vehicle).filter(Vehicle.is_active == 1).all()
        if not depot:
            print("[ERROR] Khong tim thay Depot trong DB.")
            return
        if len(orders) < 3:
            print(f"[ERROR] Chi co {len(orders)} don hang. Can it nhat 3.")
            return
        print(f"[INFO] Depot: {depot.name}")
        print(f"[INFO] Tong so Orders: {len(orders)}")
        print(f"[INFO] Tong so Vehicles: {len(vehicles)}")
        total_demand = sum(o.demand or 1 for o in orders)
        avg_capacity = sum(v.capacity or 999999 for v in vehicles) / len(vehicles) if vehicles else 999999
        k = max(2, min(len(vehicles) or 4, len(orders), math.ceil(total_demand / avg_capacity)))
        print(f"[INFO] k = {k}")
        service = RoutingService()
        points = [{"lat": o.latitude, "lon": o.longitude, "order_obj": o} for o in orders]
        clusters = service._kmeans_spatiotemporal_clustering(points, k=k)
        print(f"[INFO] So cum: {len(clusters)}")
        for i, c in enumerate(clusters):
            print(f"       Cum {i+1}: {len(c)} don")
        fig, axes = plt.subplots(1, 2, figsize=(16, 7))
        fig.suptitle("Ket qua phan cum don hang - Spatiotemporal K-Means", fontsize=16, fontweight="bold", y=1.01)
        all_lats = [o.latitude for o in orders]
        all_lons = [o.longitude for o in orders]
        ax1 = axes[0]
        ax1.scatter(all_lons, all_lats, c="#607D8B", alpha=0.65, edgecolors="white", linewidths=0.4, s=55, label=f"Don hang ({len(orders)})")
        ax1.scatter(depot.longitude, depot.latitude, c="#E53935", marker="*", s=250, zorder=5, label="Depot")
        ax1.set_title("(a) Truoc khi phan cum", fontsize=13, pad=10)
        ax1.set_xlabel("Kinh do (Longitude)", fontsize=10)
        ax1.set_ylabel("Vi do (Latitude)", fontsize=10)
        ax1.legend(fontsize=9)
        ax1.grid(True, linestyle="--", alpha=0.4)
        ax2 = axes[1]
        legend_patches = []
        for i, cluster in enumerate(clusters):
            if not cluster: continue
            c_lats = [p["lat"] for p in cluster]
            c_lons = [p["lon"] for p in cluster]
            color = COLORS[i % len(COLORS)]
            ax2.scatter(c_lons, c_lats, c=color, alpha=0.75, edgecolors="white", linewidths=0.4, s=55)
            centroid_lat = sum(c_lats) / len(c_lats)
            centroid_lon = sum(c_lons) / len(c_lons)
            ax2.scatter(centroid_lon, centroid_lat, c=color, marker="X", s=160, edgecolors="black", linewidths=0.8, zorder=6)
            legend_patches.append(mpatches.Patch(color=color, label=f"Cum {i+1} ({len(cluster)} don)"))
        ax2.scatter(depot.longitude, depot.latitude, c="#E53935", marker="*", s=250, zorder=7)
        legend_patches.append(mpatches.Patch(color="#E53935", label="Depot"))
        ax2.set_title(f"(b) Sau khi phan cum (k = {len(clusters)})", fontsize=13, pad=10)
        ax2.set_xlabel("Kinh do (Longitude)", fontsize=10)
        ax2.set_ylabel("Vi do (Latitude)", fontsize=10)
        ax2.legend(handles=legend_patches, fontsize=9, loc="best")
        ax2.grid(True, linestyle="--", alpha=0.4)
        plt.tight_layout()
        plt.savefig(OUTPUT_PATH, dpi=300, bbox_inches="tight")
        print(f"\n[SUCCESS] Da luu anh: {os.path.abspath(OUTPUT_PATH)}")
    except Exception as e:
        import traceback
        print("[ERROR]", e)
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    main()
