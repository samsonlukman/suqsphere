import { Tabs } from "expo-router";
import { Ionicons } from "@expo/vector-icons";

/**
 * Tab layout — only allowed change: add the `artisan` tab entry below.
 * Keep existing host tabs; this file shows a minimal shell with Artisan only.
 */
export default function TabLayout() {
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: "#354b32",
        tabBarInactiveTintColor: "#9ca3af",
      }}
    >
      <Tabs.Screen
        name="artisan"
        options={{
          title: "Artisan",
          tabBarLabel: "Artisan",
          tabBarIcon: ({ color, size }) => (
            <Ionicons name="hammer" size={size} color={color} />
          ),
        }}
      />
    </Tabs>
  );
}
