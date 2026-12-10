export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  // Allows to automatically instantiate createClient with right options
  // instead of createClient<Database, { PostgrestVersion: 'XX' }>(URL, KEY)
  __InternalSupabase: {
    PostgrestVersion: "17.1"
  }
  public: {
    Tables: {
      food_catalog: {
        Row: {
          aliases: string[]
          carbs_g_per_100g: number
          created_at: string
          fat_g_per_100g: number
          food_name: string
          id: string
          kcal_per_100g: number
          protein_g_per_100g: number
          serving_g: number
          serving_label: string
          source_ref: string
          updated_at: string
          version: string
        }
        ComputedFields: never
        Insert: {
          aliases?: string[]
          carbs_g_per_100g: number
          created_at?: string
          fat_g_per_100g: number
          food_name: string
          id?: string
          kcal_per_100g: number
          protein_g_per_100g: number
          serving_g: number
          serving_label: string
          source_ref: string
          updated_at?: string
          version: string
        }
        Update: {
          aliases?: string[]
          carbs_g_per_100g?: number
          created_at?: string
          fat_g_per_100g?: number
          food_name?: string
          id?: string
          kcal_per_100g?: number
          protein_g_per_100g?: number
          serving_g?: number
          serving_label?: string
          source_ref?: string
          updated_at?: string
          version?: string
        }
        Relationships: []
      }
      meal_items: {
        Row: {
          assumptions: string | null
          carbs_g: number | null
          energy_kcal: number | null
          fat_g: number | null
          food_name: string
          id: string
          line_no: number
          meal_id: string
          portion_description: string
          protein_g: number | null
          quantity_g: number | null
          source: string
          source_ref: string | null
        }
        ComputedFields: never
        Insert: {
          assumptions?: string | null
          carbs_g?: number | null
          energy_kcal?: number | null
          fat_g?: number | null
          food_name: string
          id?: string
          line_no: number
          meal_id: string
          portion_description: string
          protein_g?: number | null
          quantity_g?: number | null
          source: string
          source_ref?: string | null
        }
        Update: {
          assumptions?: string | null
          carbs_g?: number | null
          energy_kcal?: number | null
          fat_g?: number | null
          food_name?: string
          id?: string
          line_no?: number
          meal_id?: string
          portion_description?: string
          protein_g?: number | null
          quantity_g?: number | null
          source?: string
          source_ref?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "meal_items_meal_id_fkey"
            columns: ["meal_id"]
            isOneToOne: false
            referencedRelation: "meal_logs"
            referencedColumns: ["id"]
          },
        ]
      }
      meal_logs: {
        Row: {
          created_at: string
          id: string
          logged_at: string
          meal_slot: string
          request_hash: string
          request_id: string
          user_id: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          id?: string
          logged_at: string
          meal_slot: string
          request_hash: string
          request_id: string
          user_id: string
        }
        Update: {
          created_at?: string
          id?: string
          logged_at?: string
          meal_slot?: string
          request_hash?: string
          request_id?: string
          user_id?: string
        }
        Relationships: []
      }
      nutrition_goals: {
        Row: {
          carbs_g: number | null
          daily_target_kcal: number | null
          fat_g: number | null
          goal: string
          maintenance_kcal: number | null
          method_version: string | null
          protein_g: number | null
          target_source: string | null
          updated_at: string
          user_id: string
        }
        ComputedFields: never
        Insert: {
          carbs_g?: number | null
          daily_target_kcal?: number | null
          fat_g?: number | null
          goal: string
          maintenance_kcal?: number | null
          method_version?: string | null
          protein_g?: number | null
          target_source?: string | null
          updated_at?: string
          user_id: string
        }
        Update: {
          carbs_g?: number | null
          daily_target_kcal?: number | null
          fat_g?: number | null
          goal?: string
          maintenance_kcal?: number | null
          method_version?: string | null
          protein_g?: number | null
          target_source?: string | null
          updated_at?: string
          user_id?: string
        }
        Relationships: []
      }
      profiles: {
        Row: {
          activity_level: string | null
          age_years: number | null
          automated_targets_eligible: boolean
          equation_sex: string | null
          height_cm: number | null
          timezone: string
          updated_at: string
          user_id: string
        }
        ComputedFields: never
        Insert: {
          activity_level?: string | null
          age_years?: number | null
          automated_targets_eligible?: boolean
          equation_sex?: string | null
          height_cm?: number | null
          timezone?: string
          updated_at?: string
          user_id: string
        }
        Update: {
          activity_level?: string | null
          age_years?: number | null
          automated_targets_eligible?: boolean
          equation_sex?: string | null
          height_cm?: number | null
          timezone?: string
          updated_at?: string
          user_id?: string
        }
        Relationships: []
      }
      sleep_logs: {
        Row: {
          created_at: string
          ended_at: string
          id: string
          request_hash: string
          request_id: string
          started_at: string
          user_id: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          ended_at: string
          id?: string
          request_hash: string
          request_id: string
          started_at: string
          user_id: string
        }
        Update: {
          created_at?: string
          ended_at?: string
          id?: string
          request_hash?: string
          request_id?: string
          started_at?: string
          user_id?: string
        }
        Relationships: []
      }
      weight_logs: {
        Row: {
          created_at: string
          id: string
          logged_at: string
          request_hash: string
          request_id: string
          user_id: string
          weight_kg: number
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          id?: string
          logged_at: string
          request_hash: string
          request_id: string
          user_id: string
          weight_kg: number
        }
        Update: {
          created_at?: string
          id?: string
          logged_at?: string
          request_hash?: string
          request_id?: string
          user_id?: string
          weight_kg?: number
        }
        Relationships: []
      }
      workout_logs: {
        Row: {
          created_at: string
          duration_min: number
          exercises: NonNullable<Json>
          id: string
          logged_at: string
          request_hash: string
          request_id: string
          title: string
          user_id: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          duration_min: number
          exercises?: NonNullable<Json>
          id?: string
          logged_at: string
          request_hash: string
          request_id: string
          title: string
          user_id: string
        }
        Update: {
          created_at?: string
          duration_min?: number
          exercises?: NonNullable<Json>
          id?: string
          logged_at?: string
          request_hash?: string
          request_id?: string
          title?: string
          user_id?: string
        }
        Relationships: []
      }
    }
    Views: {
      [_ in never]: never
    }
    Functions: {
      list_mcp_connections: {
        Args: Record<PropertyKey, never>
        Returns: {
          client_display_name: string
          client_id: string
          created_at: string
          id: string
          revoked_at: string
          scopes: string[]
        }[]
      }
      log_meal_with_items: {
        Args: {
          p_items: Json
          p_logged_at: string
          p_meal_slot: string
          p_request_hash: string
          p_request_id: string
        }
        Returns: Json
      }
      revoke_mcp_connection: {
        Args: { p_connection_id: string }
        Returns: Json
      }
      store_pairing_code_hash: {
        Args: { p_code_hash: string; p_ttl_seconds?: number; p_user_id: string }
        Returns: Json
      }
    }
    Enums: {
      [_ in never]: never
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
}

type DatabaseWithoutInternals = Omit<Database, "__InternalSupabase">

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] &
        DefaultSchema["Views"])
    ? (DefaultSchema["Tables"] &
        DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
        Row: infer R
      }
      ? R
      : never
    : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Insert: infer I
      }
      ? I
      : never
    : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Update: infer U
      }
      ? U
      : never
    : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends (DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never) = never,
> = DefaultSchemaEnumNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
    ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
    : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends (PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never) = never,
> = PublicCompositeTypeNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
    ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
    : never

export const Constants = {
  public: {
    Enums: {},
  },
} as const
