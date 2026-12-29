// Beesan Azmi Abotouq
//1230819
//sec 1
//Dr. Alaa Hasheesh
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define _POSIX_C_SOURCE 199309L
#include <time.h>
#define MAX_CITIES 60
#define MAX_NAME 50
#define INF 1000000

int bfsDist[MAX_CITIES + 1];
int dijkstraDist[MAX_CITIES + 1];
int bfsParent[MAX_CITIES + 1];
int dijkstraParent[MAX_CITIES + 1];
int sourceIndex = 0;
double bfsTime = 0;
double dijkstraTime = 0;
int heapPos[MAX_CITIES];
typedef struct Edge   //the structer of the edge
{
    int dest;
    int weight;
    struct Edge* next;
} Edge;
typedef struct Vertex   //the structer of vertex
{
    char name[MAX_NAME];
    Edge* head;
} Vertex;
typedef struct Graph   //the structure of Graph
{
    int numVertices;
    Vertex vertices[MAX_CITIES+1];// max number of cities = 60 which is the size of the graph
} Graph;

typedef struct
{
    int vertex;
    int dist;
} HeapNode;

typedef struct
{
    HeapNode* array;
    int size;
    int capacity;
} MinHeap;
// MinHeap Functions
MinHeap* createMinHeap(int capacity)
{
    MinHeap* heap = (MinHeap*)malloc(sizeof(MinHeap));
    heap->array = (HeapNode*)malloc(capacity * sizeof(HeapNode));
    heap->size = 0;
    heap->capacity = capacity;
    return heap;
}
void swapHeapNode(MinHeap* heap, HeapNode* a, HeapNode* b)
{
    heapPos[a->vertex] = b - heap->array;
    heapPos[b->vertex] = a - heap->array;

    HeapNode temp = *a;
    *a = *b;
    *b = temp;
}
void minHeapify(MinHeap* heap, int idx)
{
    int smallest = idx;
    int left = 2*idx + 1;
    int right = 2*idx + 2;

    if(left < heap->size && heap->array[left].dist < heap->array[smallest].dist)
        smallest = left;
    if(right < heap->size && heap->array[right].dist < heap->array[smallest].dist)
        smallest = right;

    if(smallest != idx)
    {
        swapHeapNode(heap, &heap->array[smallest], &heap->array[idx]);
        minHeapify(heap, smallest);
    }
}
HeapNode extractMin(MinHeap* heap)
{
    HeapNode root = heap->array[0];
    HeapNode lastNode = heap->array[heap->size - 1];

    heap->array[0] = lastNode;

    heapPos[lastNode.vertex] = 0;
    heapPos[root.vertex] = -1;

    heap->size--;
    minHeapify(heap, 0);

    return root;
}
void decreaseKey(MinHeap* heap, int vertex, int dist)
{
    int i = heapPos[vertex];
    heap->array[i].dist = dist;

    while (i && heap->array[i].dist < heap->array[(i - 1) / 2].dist)
    {
        swapHeapNode(heap, &heap->array[i], &heap->array[(i - 1) / 2]);
        i = (i - 1) / 2;
    }
}
//  Graph Functions
Graph* createGraph()   //fun to creation the graph
{
    Graph* graph = (Graph*)malloc(sizeof(Graph));
    graph->numVertices = 0;

    for (int i = 0; i < MAX_CITIES; i++)
    {
        graph->vertices[i].head = NULL;
    }

    return graph;
}
int findCity(Graph* graph, char* name)   //function to find city
{
    for (int i = 0; i <= graph->numVertices; i++)
    {
        if (strcmp(graph->vertices[i].name, name) == 0)
            return i;
    }
    return -1;
}
int addCity(Graph* graph, char* name)   //adding city to the graph
{
    int index = findCity(graph, name);
    if (index != -1)
        return index;
    if (graph->numVertices >= MAX_CITIES)
    {
        printf("Cannot add more cities. Maximum limit reached.\n");
        return -1;
    }
    index = graph->numVertices;
    strcpy(graph->vertices[index].name, name);
    graph->vertices[index].head = NULL;
    graph->numVertices++;

    return index;

    return graph->numVertices;
}
void addEdge(Graph* graph, char* city_1, char* dest, int weight)   // to adding edge on the graph
{
//to find the city if it found but if it not found i'll add it and return it's index
    int city_1Index = addCity(graph, city_1);
    int destIndex = addCity(graph, dest);

    Edge* newEdge = (Edge*)malloc(sizeof(Edge));
    newEdge->dest = destIndex;// to reserving the index not the name
    newEdge->weight = weight;
    newEdge->next = graph->vertices[city_1Index].head;
    graph->vertices[city_1Index].head = newEdge;
//adding edge to seconed time since we dealing with undirected graph
    newEdge = (Edge*)malloc(sizeof(Edge));
    newEdge->dest = city_1Index;
    newEdge->weight = weight;
    newEdge->next = graph->vertices[destIndex].head;
    graph->vertices[destIndex].head = newEdge;
}
int getEdgeWeight(Graph* graph, int from, int to)    // function to find the distance between 2 cities
{
    Edge* temp = graph->vertices[from].head;
    while (temp)
    {
        if (temp->dest == to)
            return temp->weight;
        temp = temp->next;
    }
    return -1;
}
//  Load cities
void loadCitiesFromFile(Graph* graph)   // to read cities from file
{
    FILE* file = fopen("cities.txt", "r");
    if (!file)
    {
        printf("Cannot open file \n");
        return;
    }

    char line[150];
    while (fgets(line, sizeof(line), file))
    {
        line[strcspn(line, "\n")] = 0;

        char* src = strtok(line, "#");
        char* dest = strtok(NULL, "#");
        char* weightStr = strtok(NULL, "#");

        if (src && dest && weightStr)
        {
            int weight = atoi(weightStr);
            addEdge(graph, src, dest, weight);
        }
    }

    fclose(file);
    printf("Cities loaded successfully! Total cities: %d\n", graph->numVertices);
    printf("\n**********************\n");
}
// ------------------ BFS -----------------
void BFS(Graph* graph, int src)   // function to find BFS
{
    clock_t start = clock();
    int visited[MAX_CITIES + 1];//to avoid visiting same city more than one time
    int queue[MAX_CITIES + 1];
    int front = 0, rear = 0;
    for (int i = 0; i <= graph->numVertices; i++)
    {
        visited[i] = 0;
        bfsDist[i] = INF;
        bfsParent[i] = -1;
    }

    visited[src] = 1;
    bfsDist[src] = 0;
    queue[rear++] = src;

    while (front < rear)
    {
        int u = queue[front++];
        Edge* temp = graph->vertices[u].head;
        while (temp)
        {
            int v = temp->dest;
            if (!visited[v])
            {
                visited[v] = 1;
                bfsDist[v] = bfsDist[u] + 1;
                bfsParent[v] = u;
                queue[rear++] = v;
            }
            temp = temp->next;
        }
    }

    clock_t end = clock();
    bfsTime = (double)(end - start) / CLOCKS_PER_SEC;//to find the time on the second
}
//  Dijkstra
void Dijkstra(Graph* graph, int src)
{
    clock_t start = clock();

    for (int i = 0; i < graph->numVertices; i++)
    {
        dijkstraDist[i] = INF;
        dijkstraParent[i] = -1;
    }

    MinHeap* heap = createMinHeap(graph->numVertices);

    for (int i = 0; i < graph->numVertices; i++)
    {
        heap->array[i].vertex = i;
        heap->array[i].dist = INF;
        heapPos[i] = i;
    }

    heap->size = graph->numVertices;

    dijkstraDist[src] = 0;
    decreaseKey(heap, src, 0);

    while (heap->size > 0)
    {
        HeapNode minNode = extractMin(heap);
        int u = minNode.vertex;

        Edge* temp = graph->vertices[u].head;
        while (temp != NULL)
        {
            int v = temp->dest;
            int weight = temp->weight;

            if (heapPos[v] != -1 &&dijkstraDist[u] != INF &&dijkstraDist[u] + weight < dijkstraDist[v])
            {
                dijkstraDist[v] = dijkstraDist[u] + weight;
                dijkstraParent[v] = u;
                decreaseKey(heap, v, dijkstraDist[v]);
            }
            temp = temp->next;
        }
    }

    clock_t end = clock();
    dijkstraTime = (double)(end - start) / CLOCKS_PER_SEC;
    free(heap->array);
    free(heap);
}
//  Print Dijkstra Result
void printDijkstraResult(Graph* graph, int dest, FILE* out)
{
    int path[MAX_CITIES + 1];
    int count = 0;
    int current = dest;

    while (current != -1)
    {
        path[count++] = current;
        current = dijkstraParent[current];
    }

    int totalDistance = 0;

    fprintf(out, "Shortest Path (Dijkstra):\n");
    for (int i = count - 1; i > 0; i--)
    {
        int weight = getEdgeWeight(graph, path[i], path[i - 1]);
        fprintf(out, "%s -> %s : %d km\n",
                graph->vertices[path[i]].name,
                graph->vertices[path[i - 1]].name,
                weight);
        totalDistance += weight;
    }

    fprintf(out, "Total minimum cost: %d km\n", totalDistance);
}
//  Enter Source
void enterSourceCity(Graph* graph)
{
    char sourceName[MAX_NAME];
    printf("Enter source city: ");
    fgets(sourceName, sizeof(sourceName), stdin);
    sourceName[strcspn(sourceName, "\n")] = '\0';
    sourceIndex = findCity(graph, sourceName);
    if (sourceIndex == -1)
    {
        printf("City not found!\n");
        return;
    }
    BFS(graph, sourceIndex);
    Dijkstra(graph, sourceIndex);
    printf("Algorithms executed successfully.\n");
    printf("BFS Time: %f seconds\n", bfsTime);
    printf("Dijkstra Time: %f seconds\n", dijkstraTime);
}

void printMenu()   // fun to print menu
{
    printf("\n========== MENU ==========\n");
    printf("1. Load cities\n");
    printf("2. Enter source city\n");
    printf("3. Enter destination city\n");
    printf("4. Exit\n");
    printf("==========================\n");
    printf("Enter your choice: ");
}
int main()
{
    Graph* graph = createGraph();
    int choice;
    int citiesLoaded = 0;
    do
    {
        printMenu();
        scanf("%d", &choice);
        getchar();
        switch (choice)
        {
        case 1:
            if (citiesLoaded)
            {
                printf("Cities already loaded.\n");
            }
            else
            {
                loadCitiesFromFile(graph);
                citiesLoaded = 1;
            }
            break;
        case 2:
            if (!citiesLoaded)
            {
                printf("Please load cities first (Option 1).\n");
            }
            else
            {
                enterSourceCity(graph);
            }
            break;
        case 3:
        {
            if (!citiesLoaded)
            {
                printf("Please load cities first (Option 1).\n");
                break;
            }
            if (sourceIndex < 0)
            {
                printf("Please enter source city first (Option 2).\n");
                break;
            }
            char destName[MAX_NAME];
            printf("Enter destination city: ");
            fgets(destName, sizeof(destName), stdin);
            destName[strcspn(destName, "\n")] = '\0';
            int destIndex = findCity(graph, destName);
            if (destIndex == -1)
            {
                printf("City not found!\n");
                break;
            }
            printf("\n===== BFS Result =====\n");// ===== BFS Result =====
            int path[MAX_CITIES + 1];
            int count = 0;
            int current = destIndex;
            while (current != -1)
            {
                path[count++] = current;
                current = bfsParent[current];
            }
            int steps = 0;
            int totalDistance = 0;
            for (int i = count - 1; i > 0; i--)
            {
                steps++;
                totalDistance += getEdgeWeight(graph, path[i], path[i - 1]);
            }
            printf("Number of steps (cities visited): %d\n", steps);
            printf("Total distance of BFS path: %d km\n", totalDistance);
            for (int i = count - 1; i >= 0; i--)
            {
                printf("%s", graph->vertices[path[i]].name);
                if (i != 0)
                    printf(" -> ");
            }
            printf("\n");
            printf("\n===== Dijkstra Result =====\n");
            printDijkstraResult(graph, destIndex, stdout);
            break;
        }
        case 4:
        {
            if (sourceIndex < 0)
            {
                printf("Source city not entered. No paths to save.\n");
                break;
            }

            char destName[MAX_NAME];
            printf("Enter destination city to save paths: ");
            fgets(destName, sizeof(destName), stdin);
            destName[strcspn(destName, "\n")] = '\0';
            int destIndex = findCity(graph, destName);
            if (destIndex == -1)
            {
                printf("City not found. No paths saved.\n");
                break;
            }

            FILE* file = fopen("shortest_path.txt", "w");
            if (!file)
            {
                printf("Cannot open file for writing.\n");
                break;
            }
            fprintf(file, "===== BFS Result =====\n");
            int path[MAX_CITIES + 1];
            int count = 0;
            int current = destIndex;
            while (current != -1)
            {
                path[count++] = current;
                current = bfsParent[current];
            }
            int steps = 0;
            int totalDistance = 0;
            for (int i = count - 1; i > 0; i--)
            {
                steps++;
                totalDistance += getEdgeWeight(graph, path[i], path[i - 1]);
            }
            fprintf(file, "Number of steps (cities visited): %d\n", steps);
            fprintf(file, "Total distance of BFS path: %d km\n", totalDistance);
            for (int i = count - 1; i >= 0; i--)
            {
                fprintf(file, "%s", graph->vertices[path[i]].name);
                if (i != 0)
                    fprintf(file, " -> ");
            }
            fprintf(file, "\n");

            fprintf(file, "\n===== Dijkstra Result =====\n");
            printDijkstraResult(graph, destIndex, file);

            fclose(file);
            printf("Paths saved successfully to shortest_path.txt\n");
            printf("\nExiting program...\n");
            break;
        }
        default:
            printf("Invalid choice. Please try again.\n");
        }

    }
    while (choice != 4);
    for (int i = 1; i <= graph->numVertices; i++)
    {
        Edge* temp = graph->vertices[i].head;
        while (temp)
        {
            Edge* next = temp->next;
            free(temp);
            temp = next;
        }
    }
    free(graph);

    return 0;
}
