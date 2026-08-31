// Generic high-contrast STL inspection scene.
stl_path = "../output/brush_fit_medium_59.5mm.stl";
preview_color = "#FF6A00";

color(preview_color)
    import(stl_path, convexity = 10);
