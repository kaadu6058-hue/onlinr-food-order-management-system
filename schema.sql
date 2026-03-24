CREATE DATABASE food_order_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE food_order_db;
 
-- ─────────────────────────────────────────────────────────────
--  1. Customers
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Customers (
    Customer_ID       INT AUTO_INCREMENT PRIMARY KEY,
    Name              VARCHAR(100) NOT NULL,
    Email             VARCHAR(150) UNIQUE NOT NULL,
    Phone             VARCHAR(15)  NOT NULL,
    Address           TEXT         NOT NULL,
    City              VARCHAR(60)  NOT NULL,
    Registration_Date DATE         NOT NULL,
    Is_Active         BOOLEAN      DEFAULT TRUE
);
 
-- ─────────────────────────────────────────────────────────────
--  2. Restaurants
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Restaurants (
    Restaurant_ID INT AUTO_INCREMENT PRIMARY KEY,
    Name          VARCHAR(100)          NOT NULL,
    Cuisine_Type  VARCHAR(60)           NOT NULL,
    Address       TEXT                  NOT NULL,
    City          VARCHAR(60)           NOT NULL,
    Phone         VARCHAR(15)           NOT NULL,
    Rating        DECIMAL(3,2)          DEFAULT 0.00,
    Status        ENUM('Open','Closed') DEFAULT 'Open',
    Opening_Year  YEAR                  NOT NULL
);
 
-- ─────────────────────────────────────────────────────────────
--  3. Menu_Items
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Menu_Items (
    Item_ID       INT AUTO_INCREMENT PRIMARY KEY,
    Restaurant_ID INT             NOT NULL,
    Name          VARCHAR(100)    NOT NULL,
    Category      VARCHAR(60)     NOT NULL,
    Price         DECIMAL(10,2)   NOT NULL CHECK (Price > 0),
    Is_Veg        BOOLEAN         DEFAULT FALSE,
    Is_Available  BOOLEAN         DEFAULT TRUE,
    FOREIGN KEY (Restaurant_ID) REFERENCES Restaurants(Restaurant_ID)
        ON DELETE CASCADE ON UPDATE CASCADE
);
 
-- ─────────────────────────────────────────────────────────────
--  4. Orders
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Orders (
    Order_ID             INT AUTO_INCREMENT PRIMARY KEY,
    Customer_ID          INT           NOT NULL,
    Restaurant_ID        INT           NOT NULL,
    Order_Date           DATETIME      NOT NULL,
    Status               ENUM('Placed','Preparing','Out_for_Delivery',
                              'Delivered','Cancelled') NOT NULL,
    Total_Amount         DECIMAL(10,2) NOT NULL,
    Delivery_Charges     DECIMAL(10,2) DEFAULT 0.00,
    Special_Instructions TEXT,
    FOREIGN KEY (Customer_ID)   REFERENCES Customers(Customer_ID)
        ON UPDATE CASCADE,
    FOREIGN KEY (Restaurant_ID) REFERENCES Restaurants(Restaurant_ID)
        ON UPDATE CASCADE
);
 
-- ─────────────────────────────────────────────────────────────
--  5. Order_Items  (junction table)
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Order_Items (
    Order_Item_ID INT           AUTO_INCREMENT PRIMARY KEY,
    Order_ID      INT           NOT NULL,
    Item_ID       INT           NOT NULL,
    Quantity      INT           NOT NULL CHECK (Quantity > 0),
    Unit_Price    DECIMAL(10,2) NOT NULL CHECK (Unit_Price > 0),
    FOREIGN KEY (Order_ID) REFERENCES Orders(Order_ID) ON DELETE CASCADE,
    FOREIGN KEY (Item_ID)  REFERENCES Menu_Items(Item_ID)
);
 
-- ─────────────────────────────────────────────────────────────
--  6. Delivery_Agents
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Delivery_Agents (
    Agent_ID         INT AUTO_INCREMENT PRIMARY KEY,
    Name             VARCHAR(100) NOT NULL,
    Phone            VARCHAR(15)  UNIQUE NOT NULL,
    Vehicle_Type     VARCHAR(40)  NOT NULL,
    Is_Available     BOOLEAN      DEFAULT TRUE,
    Total_Deliveries INT          DEFAULT 0
);
 
-- ─────────────────────────────────────────────────────────────
--  7. Deliveries
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Deliveries (
    Delivery_ID     INT AUTO_INCREMENT PRIMARY KEY,
    Order_ID        INT     UNIQUE NOT NULL,
    Agent_ID        INT     NOT NULL,
    Assigned_At     DATETIME NOT NULL,
    Picked_Up_At    DATETIME,
    Delivered_At    DATETIME,
    Delivery_Status ENUM('Assigned','Picked_Up','On_The_Way','Delivered') NOT NULL,
    FOREIGN KEY (Order_ID)  REFERENCES Orders(Order_ID)          ON DELETE CASCADE,
    FOREIGN KEY (Agent_ID)  REFERENCES Delivery_Agents(Agent_ID) ON UPDATE CASCADE
);
 
-- ─────────────────────────────────────────────────────────────
--  8. Payments
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Payments (
    Payment_ID     INT AUTO_INCREMENT PRIMARY KEY,
    Order_ID       INT           UNIQUE NOT NULL,
    Amount         DECIMAL(10,2) NOT NULL,
    Payment_Date   DATETIME      NOT NULL,
    Payment_Method ENUM('UPI','Card','COD','Wallet') NOT NULL,
    Payment_Status ENUM('Paid','Pending','Failed','Refunded') NOT NULL,
    FOREIGN KEY (Order_ID) REFERENCES Orders(Order_ID) ON DELETE CASCADE
);
 
-- ─────────────────────────────────────────────────────────────
--  9. Reviews
-- ─────────────────────────────────────────────────────────────
CREATE TABLE Reviews (
    Review_ID     INT AUTO_INCREMENT PRIMARY KEY,
    Order_ID      INT  UNIQUE NOT NULL,
    Customer_ID   INT  NOT NULL,
    Restaurant_ID INT  NOT NULL,
    Rating        INT  NOT NULL CHECK (Rating BETWEEN 1 AND 5),
    Comment       TEXT,
    Review_Date   DATE NOT NULL,
    FOREIGN KEY (Order_ID)      REFERENCES Orders(Order_ID)      ON DELETE CASCADE,
    FOREIGN KEY (Customer_ID)   REFERENCES Customers(Customer_ID),
    FOREIGN KEY (Restaurant_ID) REFERENCES Restaurants(Restaurant_ID)
);
 
-- ─────────────────────────────────────────────────────────────
--  Indexes for query performance
-- ─────────────────────────────────────────────────────────────
CREATE INDEX idx_orders_customer   ON Orders(Customer_ID);
CREATE INDEX idx_orders_restaurant ON Orders(Restaurant_ID);
CREATE INDEX idx_orders_date       ON Orders(Order_Date);
CREATE INDEX idx_orders_status     ON Orders(Status);
CREATE INDEX idx_menu_restaurant   ON Menu_Items(Restaurant_ID);
CREATE INDEX idx_deliveries_agent  ON Deliveries(Agent_ID);
CREATE INDEX idx_payments_status   ON Payments(Payment_Status);
CREATE INDEX idx_reviews_restaurant ON Reviews(Restaurant_ID);