import { Header } from "@/components/Header";
import { Footer } from "@/components/Footer";
import { CategoryGrid } from "@/components/CategoryCard";
import { categories } from "@/lib/constants";

const Categories = () => {
  return (
    <div className="min-h-screen bg-background">
      <Header />

      <main className="container py-8 md:py-12">
        <div className="mb-10">
          <h1 className="text-3xl md:text-4xl font-bold text-foreground mb-3">
            Browse Categories
          </h1>
          <p className="text-muted-foreground max-w-2xl">
            Find the right expert for any job. From home repairs to vehicle maintenance, 
            explore all vocational categories available on SuqSphere Hire.
          </p>
        </div>

        <CategoryGrid categories={categories} />
      </main>

      <Footer />
    </div>
  );
};

export default Categories;
