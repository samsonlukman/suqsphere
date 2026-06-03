import { Link } from "react-router-dom";
import { Card, CardContent } from "@/components/ui/card";
import { Category } from "@/lib/constants";
import { 
  Wrench, Zap, Hammer, Car, Wind, Power, Paintbrush, Flame, 
  Scissors, Circle, Smartphone, Laptop, Box, Grid3X3, Square, 
  Frame, ChevronRight, LucideIcon
} from "lucide-react";
import { cn } from "@/lib/utils";

const iconMap: Record<string, LucideIcon> = {
  Wrench, Zap, Hammer, Car, Wind, Power, Paintbrush, Flame,
  Scissors, Circle, Smartphone, Laptop, Brick: Box, Grid3X3, Square, Frame
};

interface CategoryCardProps {
  category: Category;
  expertCount?: number;
  className?: string;
  index?: number;
}

export function CategoryCard({ category, expertCount, className, index = 0 }: CategoryCardProps) {
  const IconComponent = iconMap[category.icon] || Wrench;

  return (
    <Link to={`/experts?category=${category.id}`}>
      <Card 
        className={cn(
          "group hover:shadow-soft-lg transition-all duration-300 hover:-translate-y-1 hover:border-primary/30 cursor-pointer overflow-hidden",
          className
        )}
        style={{ animationDelay: `${index * 50}ms` }}
      >
        <CardContent className="p-4 sm:p-5 flex items-center gap-3 sm:gap-4">
          <div className={cn(
            "h-11 w-11 sm:h-12 sm:w-12 rounded-xl flex items-center justify-center transition-all duration-300",
            "bg-primary/10 group-hover:bg-primary group-hover:shadow-glow"
          )}>
            <IconComponent className={cn(
              "h-5 w-5 sm:h-6 sm:w-6 transition-colors duration-300",
              "text-primary group-hover:text-primary-foreground"
            )} />
          </div>
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-foreground group-hover:text-primary transition-colors text-sm sm:text-base">
              {category.name}
            </h3>
            <p className="text-xs sm:text-sm text-muted-foreground truncate">
              {expertCount !== undefined ? `${expertCount} experts` : category.description}
            </p>
          </div>
          <ChevronRight className="h-5 w-5 text-muted-foreground group-hover:text-primary group-hover:translate-x-1 transition-all flex-shrink-0" />
        </CardContent>
      </Card>
    </Link>
  );
}

interface CategoryGridProps {
  categories: Category[];
  limit?: number;
  className?: string;
}

export function CategoryGrid({ categories, limit, className }: CategoryGridProps) {
  const displayCategories = limit ? categories.slice(0, limit) : categories;

  return (
    <div className={cn(
      "grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-3 sm:gap-4",
      className
    )}>
      {displayCategories.map((category, index) => (
        <CategoryCard key={category.id} category={category} index={index} />
      ))}
    </div>
  );
}
