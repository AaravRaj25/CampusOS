import { apiClient } from "@/lib/axios";
import type { DashboardOverview } from "@/types/dashboard";

export const dashboardApi = {
  getOverview: async (): Promise<DashboardOverview> => {
    const { data } = await apiClient.get<DashboardOverview>(
      "/dashboard/overview",
    );
    return data;
  },
};
