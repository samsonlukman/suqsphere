import { useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { ExpertCard } from "@/components/ExpertCard";
import { AnimatedElement } from "@/components/ui/animated-element";
import { ExpertCardSkeleton } from "@/components/ui/skeleton-card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import { Badge } from "@/components/ui/badge";
import { categories, nigerianStates, lagosAreas } from "@/lib/constants";
import { useExperts } from "@/hooks/useExperts";
import { Search, MapPin, Filter, X, SlidersHorizontal, UserPlus, ChevronDown, DollarSign, LayoutGrid, List } from "lucide-react";
import { Slider } from "@/components/ui/slider";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetTrigger, SheetFooter, SheetClose } from "@/components/ui/sheet";
import { cn } from "@/lib/utils";

const ExpertsDirectory = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [searchQuery, setSearchQuery] = useState(searchParams.get("q") || "");
  const [selectedCategory, setSelectedCategory] = useState(searchParams.get("category") || "all");
  const [selectedState, setSelectedState] = useState(searchParams.get("state") || "all");
  const [selectedArea, setSelectedArea] = useState(searchParams.get("area") || "all");
  const [sortBy, setSortBy] = useState<"rating" | "reviews" | "experience" | "jobs" | "price_low" | "price_high">("rating");
  const [showVerifiedOnly, setShowVerifiedOnly] = useState(false);
  const [showAvailableOnly, setShowAvailableOnly] = useState(false);
  const [priceRange, setPriceRange] = useState<[number, number]>([0, 50000]);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");

  // Fetch experts from database
  const { data: experts = [], isLoading, error } = useExperts({
    categoryId: selectedCategory,
    state: selectedState,
    area: selectedArea,
    verifiedOnly: showVerifiedOnly,
    availableOnly: showAvailableOnly,
    minPrice: priceRange[0] > 0 ? priceRange[0] : undefined,
    maxPrice: priceRange[1] < 50000 ? priceRange[1] : undefined,
    sortBy,
    searchQuery,
  });

  const clearFilters = () => {
    setSearchQuery("");
    setSelectedCategory("all");
    setSelectedState("all");
    setSelectedArea("all");
    setShowVerifiedOnly(false);
    setShowAvailableOnly(false);
    setPriceRange([0, 50000]);
    setSearchParams({});
  };

  const hasActiveFilters = searchQuery || selectedCategory !== "all" || selectedState !== "all" || showVerifiedOnly || showAvailableOnly || priceRange[0] > 0 || priceRange[1] < 50000;
  
  const activeFilterCount = [
    selectedCategory !== "all",
    selectedState !== "all",
    showVerifiedOnly,
    showAvailableOnly,
    priceRange[0] > 0 || priceRange[1] < 50000,
  ].filter(Boolean).length;

  const FilterPanel = ({ isMobile = false }: { isMobile?: boolean }) => (
    <div className={cn("space-y-5", isMobile && "pb-24")}>
      {/* Category */}
      <div>
        <label className="text-sm font-medium text-foreground mb-2 block">Category</label>
        <Select value={selectedCategory} onValueChange={setSelectedCategory}>
          <SelectTrigger className={cn(isMobile && "h-12")}>
            <SelectValue placeholder="All Categories" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Categories</SelectItem>
            {categories.map((cat) => (
              <SelectItem key={cat.id} value={cat.id}>{cat.name}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* State */}
      <div>
        <label className="text-sm font-medium text-foreground mb-2 block">State</label>
        <Select value={selectedState} onValueChange={setSelectedState}>
          <SelectTrigger className={cn(isMobile && "h-12")}>
            <SelectValue placeholder="All States" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All States</SelectItem>
            {nigerianStates.map((state) => (
              <SelectItem key={state} value={state}>{state}</SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Area (Lagos only for now) */}
      {selectedState === "Lagos" && (
        <div>
          <label className="text-sm font-medium text-foreground mb-2 block">Area</label>
          <Select value={selectedArea} onValueChange={setSelectedArea}>
            <SelectTrigger className={cn(isMobile && "h-12")}>
              <SelectValue placeholder="All Areas" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Areas</SelectItem>
              {lagosAreas.map((area) => (
                <SelectItem key={area} value={area}>{area}</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      )}

      {/* Price Range */}
      <div>
        <label className="text-sm font-medium text-foreground mb-2 block">
          Price Range (₦/hr)
        </label>
        <div className="px-1">
          <Slider
            value={priceRange}
            onValueChange={(val) => setPriceRange(val as [number, number])}
            min={0}
            max={50000}
            step={500}
            className="mb-2"
          />
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>₦{priceRange[0].toLocaleString()}</span>
            <span>₦{priceRange[1].toLocaleString()}</span>
          </div>
        </div>
      </div>

      {/* Checkboxes */}
      <div className="space-y-4">
        <label className="text-sm font-medium text-foreground block">Filters</label>
        <div 
          className={cn(
            "flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-colors",
            showVerifiedOnly ? "border-primary bg-primary/5" : "border-border hover:border-primary/50"
          )}
          onClick={() => setShowVerifiedOnly(!showVerifiedOnly)}
        >
          <Checkbox 
            id="verified" 
            checked={showVerifiedOnly} 
            onCheckedChange={(checked) => setShowVerifiedOnly(checked as boolean)}
            className="h-5 w-5"
          />
          <label htmlFor="verified" className="text-sm cursor-pointer flex-1">
            Verified experts only
          </label>
        </div>
        <div 
          className={cn(
            "flex items-center gap-3 p-3 rounded-lg border cursor-pointer transition-colors",
            showAvailableOnly ? "border-primary bg-primary/5" : "border-border hover:border-primary/50"
          )}
          onClick={() => setShowAvailableOnly(!showAvailableOnly)}
        >
          <Checkbox 
            id="available" 
            checked={showAvailableOnly} 
            onCheckedChange={(checked) => setShowAvailableOnly(checked as boolean)}
            className="h-5 w-5"
          />
          <label htmlFor="available" className="text-sm cursor-pointer flex-1">
            Available now
          </label>
        </div>
      </div>

      {hasActiveFilters && !isMobile && (
        <Button variant="ghost" className="w-full" onClick={clearFilters}>
          <X className="h-4 w-4 mr-2" />
          Clear Filters
        </Button>
      )}
    </div>
  );

  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-6 md:py-8 pb-24 md:pb-8">
        {/* Page Header */}
        <AnimatedElement animation="fade-in-up">
          <div className="mb-6 md:mb-8">
            <h1 className="text-2xl sm:text-3xl md:text-4xl font-bold text-foreground mb-1 md:mb-2">
              Find Experts
            </h1>
            <p className="text-muted-foreground text-sm md:text-base">
              Browse verified vocational professionals in your area
            </p>
          </div>
        </AnimatedElement>

        {/* Search Bar */}
        <AnimatedElement animation="fade-in-up" delay={100}>
          <div className="flex flex-col sm:flex-row gap-3 mb-6 md:mb-8">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground" />
              <Input
                placeholder="Search by name, skill, or keyword..."
                className="pl-10 h-12"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
              />
            </div>
            
            <div className="flex gap-2 sm:gap-3">
              {/* Sort */}
              <Select value={sortBy} onValueChange={(v) => setSortBy(v as typeof sortBy)}>
                <SelectTrigger className="w-full sm:w-[160px] h-12">
                  <SlidersHorizontal className="h-4 w-4 mr-2 flex-shrink-0" />
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="rating">Highest Rated</SelectItem>
                  <SelectItem value="reviews">Most Reviews</SelectItem>
                  <SelectItem value="experience">Most Experienced</SelectItem>
                  <SelectItem value="jobs">Most Jobs</SelectItem>
                  <SelectItem value="price_low">Lowest Price</SelectItem>
                  <SelectItem value="price_high">Highest Price</SelectItem>
                </SelectContent>
              </Select>

              {/* Mobile Filter Button */}
              <Sheet open={mobileFiltersOpen} onOpenChange={setMobileFiltersOpen}>
                <SheetTrigger asChild>
                  <Button variant="outline" className="h-12 lg:hidden relative">
                    <Filter className="h-4 w-4 sm:mr-2" />
                    <span className="hidden sm:inline">Filters</span>
                    {activeFilterCount > 0 && (
                      <Badge className="absolute -top-2 -right-2 h-5 w-5 p-0 flex items-center justify-center text-xs">
                        {activeFilterCount}
                      </Badge>
                    )}
                  </Button>
                </SheetTrigger>
                <SheetContent side="bottom" className="h-[85vh] rounded-t-3xl">
                  <SheetHeader className="text-left pb-4 border-b">
                    <SheetTitle className="flex items-center justify-between">
                      <span>Filters</span>
                      {hasActiveFilters && (
                        <Button variant="ghost" size="sm" onClick={clearFilters}>
                          Clear all
                        </Button>
                      )}
                    </SheetTitle>
                  </SheetHeader>
                  <div className="mt-6 overflow-y-auto h-full">
                    <FilterPanel isMobile />
                  </div>
                  <SheetFooter className="absolute bottom-0 left-0 right-0 p-4 bg-background border-t">
                    <SheetClose asChild>
                      <Button className="w-full h-12" size="lg">
                        Show {experts.length} Results
                      </Button>
                    </SheetClose>
                  </SheetFooter>
                </SheetContent>
              </Sheet>
            </div>
          </div>
        </AnimatedElement>

        {/* Active Filters Badges */}
        {hasActiveFilters && (
          <AnimatedElement animation="fade-in-up" delay={150}>
            <div className="flex flex-wrap gap-2 mb-4 md:mb-6">
              {selectedCategory !== "all" && (
                <Badge variant="secondary" className="gap-1 h-8 px-3">
                  {categories.find(c => c.id === selectedCategory)?.name}
                  <X className="h-3 w-3 cursor-pointer ml-1" onClick={() => setSelectedCategory("all")} />
                </Badge>
              )}
              {selectedState !== "all" && (
                <Badge variant="secondary" className="gap-1 h-8 px-3">
                  {selectedState}
                  <X className="h-3 w-3 cursor-pointer ml-1" onClick={() => setSelectedState("all")} />
                </Badge>
              )}
              {showVerifiedOnly && (
                <Badge variant="secondary" className="gap-1 h-8 px-3">
                  Verified Only
                  <X className="h-3 w-3 cursor-pointer ml-1" onClick={() => setShowVerifiedOnly(false)} />
                </Badge>
              )}
              {showAvailableOnly && (
                <Badge variant="secondary" className="gap-1 h-8 px-3">
                  Available Now
                  <X className="h-3 w-3 cursor-pointer ml-1" onClick={() => setShowAvailableOnly(false)} />
                </Badge>
              )}
              {(priceRange[0] > 0 || priceRange[1] < 50000) && (
                <Badge variant="secondary" className="gap-1 h-8 px-3">
                  ₦{priceRange[0].toLocaleString()} - ₦{priceRange[1].toLocaleString()}
                  <X className="h-3 w-3 cursor-pointer ml-1" onClick={() => setPriceRange([0, 50000])} />
                </Badge>
              )}
            </div>
          </AnimatedElement>
        )}

        <div className="flex gap-8">
          {/* Desktop Sidebar Filters */}
          <aside className="hidden lg:block w-64 flex-shrink-0">
            <AnimatedElement animation="slide-in">
              <div className="sticky top-24 bg-card rounded-xl border p-6">
                <h3 className="font-semibold text-foreground mb-4 flex items-center gap-2">
                  <Filter className="h-4 w-4" />
                  Filters
                </h3>
                <FilterPanel />
              </div>
            </AnimatedElement>
          </aside>

          {/* Results */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center justify-between mb-4 md:mb-6">
              <p className="text-muted-foreground text-sm md:text-base">
                {isLoading ? (
                  "Loading experts..."
                ) : (
                  <>Showing <span className="font-semibold text-foreground">{experts.length}</span> experts</>
                )}
              </p>
              {/* Grid/List Toggle - Desktop only */}
              <div className="hidden md:flex items-center gap-1 bg-muted rounded-lg p-1">
                <Button
                  variant={viewMode === "grid" ? "default" : "ghost"}
                  size="icon"
                  className="h-8 w-8"
                  onClick={() => setViewMode("grid")}
                >
                  <LayoutGrid className="h-4 w-4" />
                </Button>
                <Button
                  variant={viewMode === "list" ? "default" : "ghost"}
                  size="icon"
                  className="h-8 w-8"
                  onClick={() => setViewMode("list")}
                >
                  <List className="h-4 w-4" />
                </Button>
              </div>
            </div>

            {isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4 md:gap-6">
                {[1, 2, 3, 4, 5, 6].map((i) => (
                  <ExpertCardSkeleton key={i} />
                ))}
              </div>
            ) : experts.length > 0 ? (
              <>
                {/* Mobile: Compact cards */}
                <div className="grid grid-cols-1 gap-3 md:hidden">
                  {experts.map((expert, index) => (
                    <AnimatedElement key={expert.id} animation="fade-in-up" delay={index * 50}>
                      <ExpertCard expert={expert} variant="compact" />
                    </AnimatedElement>
                  ))}
                </div>
                
                {/* Desktop: Grid or List view */}
                <div className={cn(
                  "hidden md:grid gap-6",
                  viewMode === "grid" ? "md:grid-cols-2 xl:grid-cols-3" : "md:grid-cols-1"
                )}>
                  {experts.map((expert, index) => (
                    <AnimatedElement key={expert.id} animation="fade-in-up" delay={index * 50}>
                      <ExpertCard expert={expert} variant={viewMode === "list" ? "list" : "default"} />
                    </AnimatedElement>
                  ))}
                </div>
              </>
            ) : (
              <AnimatedElement animation="fade-in-up">
                <div className="text-center py-12 md:py-16">
                  <div className="w-16 h-16 rounded-full bg-muted flex items-center justify-center mx-auto mb-4">
                    <UserPlus className="h-8 w-8 text-muted-foreground" />
                  </div>
                  <h3 className="text-lg font-semibold text-foreground mb-2">
                    {hasActiveFilters ? "No experts found" : "No experts registered yet"}
                  </h3>
                  <p className="text-muted-foreground mb-4 max-w-md mx-auto text-sm md:text-base px-4">
                    {hasActiveFilters 
                      ? "Try adjusting your search or filters to find more experts."
                      : "Be one of the first verified experts on SuqSphere Hire."}
                  </p>
                  {hasActiveFilters ? (
                    <Button variant="outline" onClick={clearFilters}>
                      Clear All Filters
                    </Button>
                  ) : (
                    <Button asChild>
                      <Link to="/register">Register as Expert</Link>
                    </Button>
                  )}
                </div>
              </AnimatedElement>
            )}
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
};

export default ExpertsDirectory;